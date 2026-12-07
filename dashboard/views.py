from django.shortcuts import render,redirect
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.decorators import login_required
from django.http import StreamingHttpResponse
import cv2
import threading


from .models import Camera, Video,Report, Alert
from .forms import VideoUploadForm
from .ai_module import analyze_video
from .utils import admin_required,officer_required,process_video, alert_message


import time
from django.core.mail import send_mail
from django.contrib.auth import get_user_model 
from django.utils import timezone



#GENERATING PERIODIC SUMMARY AFTER 3 MINUTES
#It also deletes Alert Entries from the database after processing


# LOGIN 
def user_login(request):#POST request
    error = None
    if request.method == 'POST':
        #Checks whether the details used in the login are correct
        user = authenticate(
            username = request.POST['username'],
            password = request.POST['password']
        )
        #if the user is in the database and is an admin, he is directed to admin dashboard and if an officer, he is directed to officer dashboard
        if user:
            auth_login(request,user)#A new session 
            return redirect('admin_dashboard' if user.role=='admin' else 'officer_dashboard')
        else:
            error = "INVALID USERNAME OR PASSWORD"
    
    #in case of an error it returns the Login page again
    return render(request,'index.html',{'error':error})

#HomePage
# def home(request):
#     return render(request, 'home.html')

 
#ADMIN'S DASHBOARD
@login_required
@admin_required
def admin_dashboard(request):
    print("It Gets to the Admin Dashboard")
    form = VideoUploadForm()
    print("Rendering Admin Dashboard with cameras:", Camera.objects.all())
    User = get_user_model()
    return render(request,'admin.html',{
        'users' : User.objects.all(),
        'cameras' : Camera.objects.all(),
        'reports' : Report.objects.order_by('-created_at')[:5],#Only renders the latest 5 reports to the admin
        'videos' : Video.objects.all(),
        'alerts' : Alert.objects.all(),
        'form' : form     
    })    
    # return render(request, 'admin_dashboard.html')

#OFFICER'S DASHBOARD
@login_required
@officer_required
def officer_dashboard(request):
    return render(request,'officer.html',{
        'cameras' : Camera.objects.all(),
        'alerts' : Alert.objects.order_by('-timestamp')[:5],#Only renders the latest 5 alerts to the officer
        'reports' : Report.objects.all(),
        
    }) 
    
    
#HOW WE UPLOAD THE VIDEO IN OFFLINE MODE
@login_required
@admin_required
def upload_video(request):
    
    form = VideoUploadForm(request.POST or None, request.FILES or None)
    upload_time = timezone.now()
    if form.is_valid():
        video = form.save(commit=False)
        video.uploaded_by = request.user
        video.save()#Saves the Video to the /videos folder as specified by our dbase schema.
        
        threading.Thread(target=process_video, args=(video, request.user, upload_time)).start()#Starts the video processing in a separate thread to avoid blocking the main thread (Admin Dashboard)
        return redirect('admin_dashboard')
    return render(request, 'admin.html', {'form': form})



#LIVESTREAMING ONLINE FEED
def generate_frames(camera_id):
    camera = Camera.objects.get(id = camera_id)
    url = camera.ip_address
    cam= cv2.VideoCapture(url)#Phone IP
    
    if not cam.isOpened():
        print("Camera not opening")
    else:
        print("Camera opened succesfully")
        
    last_alert_time = 0
    AlertCoolDown = 10  #ALERTS are updated after 10 seconds to optimize the database.

    while True:
        success, frame = cam.read()
        if not success:
            break
        
        alerts = analyze_video(frame, camera_id=camera_id)
        current_time = time.time()
    
        
        if alerts and (current_time - last_alert_time > AlertCoolDown):
            for msg in alerts:
                alert_message(msg)
            last_alert_time = current_time# This ensures that alerts are sent after one minute to optimize the Database
                   
        #Sending the frames in byte form
        _,buffer = cv2.imencode('.jpg',frame)
        frame = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        
        
def video_feed(request, camera_id):
    # camera = Camera.objects.get(id = camera_id)#Used when wanting to load different feeds from the IP webcam
    
    #This loads the videos in frames.
    return StreamingHttpResponse(
        generate_frames(camera_id),
        content_type = 'multipart/x-mixed-replace; boundary=frame'
    )
    
def user_logout(request):
    logout(request)
    return redirect('login')