import time

from django.utils import timezone
from .models import Alert, Report
from django.contrib.auth import get_user_model
from playsound import playsound

#FOR AUTOMATIC REPORT GENERATION OF FRAMES FROM ONLINE FEED
#IT RUNS AUTOMATICALLY VIA THREADING
def generate_periodic_summary():
    while True: 
        #Determining the last report time
        last_report = Report.objects.order_by('-created_at').first()
        last_time = last_report.created_at if last_report else timezone.make_aware(timezone.datetime.min)
        
        #Fetching the Alerts to process from last report time to now
        alerts_to_process = Alert.objects.filter(timestamp__gt=last_time, processed=False) #where time if gt the last report time
        
        if alerts_to_process.exists():
            
            #Grouping  alerts with the same message
            messages_count = {}
            for alert in alerts_to_process:
                msg = alert.message
                messages_count[msg] = messages_count.get(msg,0)+1#Keeps count of how many times this particular message appears
                
            
            #Summary Report
            summary_text = f"Summary generated at {timezone.now()}\n\n"
            summary_text += "Detected Risk Scores \n"
            jumper = False
            for msg,count in messages_count.items():
                if count >=5:
                    risk = 'HIGH'
                    jumper = True
                    summary_text += f"Message: {msg},Count: {count},Risk Score: {risk}\n"
                    
                elif count >=3:
                    risk = "MODERATE"
                    jumper=True 
                    summary_text += f"Message: {msg},Count: {count},Risk Score: {risk}\n"
                else:
                    continue
            
            #save and link report to an admin
            if jumper:
                User =get_user_model()
                admin_user = User.objects.filter(role= 'admin').first()
                Report.objects.create(
                    video = None,
                    generated_by=admin_user,
                    summary =summary_text
                )
                print("ONLINE FEED SUMMARY GENERATED!!")
                playsound('dashboard/sounds/alert_sound.mp3')#Plays an alert sound when a summary is generated
            
            
            #Delete Processed alerts
            alerts_to_process.update(processed = True) # Marks the alerts as processed instead of deleting them, so we can keep a historical record of all alerts in the database.
            # Alert.objects.filter(processed = True).delete()# This is for testing purposes to clear the database of alerts after processing. In production, we might want to keep them for historical analysis.
        
        
        time.sleep(180) # Sleep for 3 minutes before generating the next summary report 
         
    
#FOR GENERATION OF REPORT SUMMARY FROM THE OFFLINE FEED
def generate_video_summary(video,upload_time):
    #Uses only the alerts associated with the uploaded video
    
    alerts_to_process = Alert.objects.filter(video=video)
    if not alerts_to_process.exists():
        return "No Alerts Detected in this Video"
    
    messages_count = {}
    
    for alert in alerts_to_process:
        msg = alert.message
        messages_count[msg]=messages_count.get(msg,0)+1
        
    summary_text = f"Summary of the video {video} uploaded at {upload_time}\n\n"
    summary_text += "Detected Risk Scores: \n"
    jumper = False
    for msg, count in messages_count.items():
        if count >= 5:
            risk = "HIGH"
            jumper = True
            summary_text += f"Alert Message: {msg}, Count: {count}, Risk Score: {risk}"
            
        elif count >=3:
            risk= "MODERATE"
            jumper = True
            summary_text += f"Alert Message: {msg}, Count: {count}, Risk Score: {risk}"
        else:
            continue
    
    if jumper:
        print("OFFLINE VIDEO SUMMARY COMPLETED!!")
        playsound('dashboard/sounds/alert_sound.mp3')#Plays an alert sound when a summary is generated

        return summary_text
    
    return None
