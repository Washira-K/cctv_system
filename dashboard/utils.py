from django.http import HttpResponseForbidden

from .models import Alert, Report
from django.contrib.auth import get_user_model
from django.utils import timezone
import time
import cv2
from .report_generator import generate_video_summary
from .ai_module import analyze_video


User = get_user_model()
DEFAULT_CAMERA_ID = 0 # for offline video processing

#This one ensures the logged person in an admin
def admin_required(view_func):
    def wrapper(request,*args,**kwargs):
        if request.user.role != 'admin':
            return HttpResponseForbidden("Admins Only")
        return view_func(request, *args,**kwargs)
    return wrapper

#This djang decorator ensures that the logged person is an officer
def officer_required(view_func):
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'officer':
            return HttpResponseForbidden("Officers")
        return view_func(request,*args, **kwargs)
    return wrapper


#UPDATING ALERTS AND SENDING ALERTS VIA EMAIL
def alert_message(msg,video=None):
    User = get_user_model()
    print("ALERT: ", msg)
    Alert.objects.create(
        message = msg,
        video = video
        )
     

def process_video(video, user,upload_time):
    #THE AI PROCESSOR Using our AI models
        offline_cap = cv2.VideoCapture(video.file.path)
        last_alert_time = 0
        AlertCoolDown = 10  #ALERTS are updated after 10 seconds to optimize the database.
        
    
        while True:
            ret, frame = offline_cap.read()
            
            if not ret:
                break #Stops the reading when the video is over
            
            alerts = analyze_video(frame, camera_id=DEFAULT_CAMERA_ID)
            current_time = time.time()
            
            if alerts and current_time-last_alert_time > AlertCoolDown:
                for msg in alerts:
                    alert_message(msg,video)
                    
                last_alert_time = current_time
                    
        offline_cap.release()#Releases the video after processing to free up resources
        
        #CREATES A NEW REPORT FROM VIDEO UPLOADED
        summary = generate_video_summary(video, upload_time)
        
        if summary:
            Report.objects.create(
                video =video,
                generated_by = user,
                summary = summary
            )
        
        
