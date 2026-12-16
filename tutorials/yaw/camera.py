"""Overhead RGB-D measurement. No Gazebo model or test input."""
import queue
import cv2
import numpy as np
import rospy, tf2_ros, message_filters
from sensor_msgs.msg import CameraInfo, Image
from cv_bridge import CvBridge
from tf.transformations import quaternion_matrix

def capture():
    buf=tf2_ros.Buffer()
    listener=tf2_ros.TransformListener(buf)
    frames=queue.Queue()
    streams=[message_filters.Subscriber('/rgbd/'+t,Image,queue_size=2,buff_size=4194304)
             for t in ('color/image_raw','depth/image_raw')]
    sync=message_filters.ApproximateTimeSynchronizer(streams,5,.025)
    sync.registerCallback(lambda a,b:frames.put((a,b)))
    try:
        info=rospy.wait_for_message('/rgbd/depth/camera_info',CameraInfo,timeout=8)
        since=rospy.Time.now()
        pairs=[]
        while len(pairs)<3:
            a,b=frames.get(timeout=6)
            if min(a.header.stamp,b.header.stamp)>since:
                pairs.append((a,b))
    finally:
        for s in streams: s.unregister()
    tf=buf.lookup_transform('world',info.header.frame_id,rospy.Time(0),rospy.Duration(3)).transform
    r,t=tf.rotation,tf.translation
    rotation=quaternion_matrix([r.x,r.y,r.z,r.w])[:3,:3]
    origin=np.array([t.x,t.y,t.z])
    bridge=CvBridge()
    for a,b in pairs:
        if a.header.frame_id!=b.header.frame_id or b.header.frame_id!=info.header.frame_id or b.encoding!='32FC1':
            raise ValueError('RGB-D frames or units invalid')
        yield bridge.imgmsg_to_cv2(a,'bgr8'),bridge.imgmsg_to_cv2(b),np.array(info.K).reshape(3,3),rotation,origin

def locate(image,depth,K,R,origin):
    hsv=cv2.cvtColor(image,cv2.COLOR_BGR2HSV)
    if image.shape[:2]!=depth.shape or depth.shape!=(480,640):
        raise ValueError('RGB-D resolution mismatch')
    # Gazebo OpenNI reports one-based principal points; OpenCV uses zero-based pixel centres.
    fx,fy=K[0,0],K[1,1]
    cx,cy=K[0,2]-1,K[1,2]-1
    if abs(cx-319.5)>.01 or abs(cy-239.5)>.01:
        raise ValueError('unexpected camera calibration')
    marked=image.copy()
    angles=[]
    def patch(name,lo,hi,side):
        mask=cv2.inRange(hsv,lo,hi)>0
        mask &= np.isfinite(depth)&(depth>.3)&(depth<1.2)
        if mask.sum()<150: raise RuntimeError('missing '+name)
        z=np.median(depth[mask])
        mask &= abs(depth-z)<.001
        if name=='Box':
            # Fill the coloured dot only when it lies inside the top face.
            contours,_=cv2.findContours(mask.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
            filled=np.zeros(depth.shape,'uint8')
            cv2.drawContours(filled,contours,-1,1,-1)
            mask=filled.astype(bool)
        count,labels,stats,centers=cv2.connectedComponentsWithStats(mask.astype('uint8'))
        ids=[i for i in range(1,count) if stats[i,4]>120]
        if len(ids)!=1: raise RuntimeError('ambiguous '+name)
        i=ids[0]
        x,y,w,h,n=stats[i]
        u,v=centers[i]
        pos=origin+R@np.array([(u-cx)*z/fx,(v-cy)*z/fy,z])
        region=labels==i
        contour=cv2.findNonZero(region.astype('uint8'))
        rect=cv2.minAreaRect(contour)
        extents=np.array(rect[1])+1
        if np.max(np.abs(extents*z/fx-side))>.003 or n<.93*np.prod(extents):
            raise RuntimeError('occluded or wrong size '+name)
        cv2.polylines(marked,[np.rint(cv2.boxPoints(rect)).astype('int32')],True,(0,255,255),1)
        text=f'{name} ({pos[0]:.3f}, {pos[1]:.3f}) m'
        if name=='Box':
            dot=(cv2.inRange(hsv,(88,140,130),(116,255,255))>0)&region&(abs(depth-z)<.001)
            yy,xx=np.where(dot)
            if not 14<=len(xx)<=43 or not .009<np.hypot(xx.mean()-u,yy.mean()-v)*z/fx<.015:
                raise RuntimeError('invalid heading dot')
            def direction(dx,dy):
                a,b,_=R@np.array([dx/fx,dy/fy,0])
                return np.degrees(np.arctan2(b,a))
            heading=direction(xx.mean()-u,yy.mean()-v)
            # Use parallel edges, not PCA (the square has equal principal moments).
            angle=np.deg2rad(rect[2])
            edge=direction(np.cos(angle),np.sin(angle))
            full=(edge+90*round((heading-edge)/90)+180)%360-180
            if abs((full-heading+180)%360-180)>8:
                raise RuntimeError('dot and edges disagree')
            angles.append(full)
            end=(round(u+32*np.cos(np.radians(full))),round(v-32*np.sin(np.radians(full))))
            cv2.arrowedLine(marked,(round(u),round(v)),end,(40,10,10),2,tipLength=.25)
            text+=f'  yaw {full:+.1f} deg'
            y-=13
        else:
            cv2.drawMarker(marked,(round(u),round(v)),(25,25,25),cv2.MARKER_CROSS,13,2)
        for color,thickness in [((18,24,32),3),((255,255,255),1)]:
            cv2.putText(marked,text,(x-55,y-10),cv2.FONT_HERSHEY_SIMPLEX,.46,color,thickness,cv2.LINE_AA)
        return pos
    top=patch('Box',(4,145,130),(22,255,255),.04)
    pad=patch('Goal',(54,30,180),(85,160,255),.09)
    if not (.37<top[0]<.55 and -.215<top[1]<-.045 and abs(top[2]-.18)<.004 and
            .39<pad[0]<.53 and .08<pad[1]<.18 and abs(pad[2]-.12)<.003):
        raise RuntimeError('measurement outside workspace')
    return np.r_[top,pad,angles[0]],marked

def detect(folder):
    samples=[]
    for image,depth,K,R,origin in capture():
        pos,marked=locate(image,depth,K,R,origin)
        samples.append(pos)
    samples=np.array(samples)
    samples[:,6]=np.degrees(np.unwrap(np.radians(samples[:,6])))
    if np.max(np.ptp(samples[:,:6],axis=0))>.001 or np.ptp(samples[:,6])>1:
        raise RuntimeError('unstable RGB-D estimate')
    cv2.imwrite(str(folder/'detection.png'),marked)
    cv2.imwrite(str(folder/'color.png'),image)
    np.save(folder/'depth.npy',depth)
    np.savez(folder/'calibration.npz',K=K,R=R,origin=origin)
    return np.median(samples,axis=0)
