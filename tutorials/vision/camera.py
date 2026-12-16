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
    def patch(name,lo,hi,side):
        mask=cv2.inRange(hsv,lo,hi)>0
        mask &= np.isfinite(depth)&(depth>.3)&(depth<1.2)
        if mask.sum()<150: raise RuntimeError('missing '+name)
        z=np.median(depth[mask])
        mask &= abs(depth-z)<.001
        count,_,stats,centers=cv2.connectedComponentsWithStats(mask.astype('uint8'))
        ids=[i for i in range(1,count) if stats[i,4]>120]
        if len(ids)!=1: raise RuntimeError('ambiguous '+name)
        i=ids[0]
        x,y,w,h,n=stats[i]
        if max(abs(w*z/fx-side),abs(h*z/fy-side))>.003 or n<.96*w*h:
            raise RuntimeError('occluded or wrong size '+name)
        u,v=centers[i]
        pos=origin+R@np.array([(u-cx)*z/fx,(v-cy)*z/fy,z])
        cv2.rectangle(marked,(x-2,y-2),(x+w+1,y+h+1),(0,255,255),1)
        cv2.drawMarker(marked,(round(u),round(v)),(25,25,25),cv2.MARKER_CROSS,13,2)
        text=f'{name} ({pos[0]:.3f}, {pos[1]:.3f}) m'
        for color,thickness in [((18,24,32),3),((255,255,255),1)]:
            cv2.putText(marked,text,(x-55,y-10),cv2.FONT_HERSHEY_SIMPLEX,.46,color,thickness,cv2.LINE_AA)
        return pos
    top=patch('Box',(4,145,130),(22,255,255),.04)
    pad=patch('Goal',(54,30,180),(85,160,255),.09)
    if not (.37<top[0]<.55 and -.215<top[1]<-.045 and abs(top[2]-.18)<.004 and
            .39<pad[0]<.53 and .08<pad[1]<.18 and abs(pad[2]-.12)<.003):
        raise RuntimeError('measurement outside workspace')
    return np.r_[top,pad],marked

def detect(folder):
    samples=[]
    for image,depth,K,R,origin in capture():
        pos,marked=locate(image,depth,K,R,origin)
        samples.append(pos)
    if np.max(np.ptp(samples,axis=0))>.001:
        raise RuntimeError('unstable RGB-D estimate')
    cv2.imwrite(str(folder/'detection.png'),marked)
    cv2.imwrite(str(folder/'color.png'),image)
    np.save(folder/'depth.npy',depth)
    np.savez(folder/'calibration.npz',K=K,R=R,origin=origin)
    return np.median(samples,axis=0)
