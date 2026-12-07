from django.db import models
from django.contrib.auth.models import AbstractUser
 #Our Database Models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin','Security Admin'),
        ('officer','Surveillance Officer')
    )
    role = models.CharField(max_length=10,choices=ROLE_CHOICES)
    email = models.EmailField()
    
class Camera(models.Model):
    name = models.CharField(max_length=100)
    ip_address = models.URLField()
    


class Video(models.Model):
    uploaded_by = models.ForeignKey(User,on_delete=models.CASCADE)
    file = models.FileField(upload_to='videos/')#Django helps us to autosave uploaded videos to the /videos folder
    uploaded_at = models.DateTimeField(auto_now_add = True)

class Alert(models.Model):
    camera = models.ForeignKey(
        Camera, 
        null=True,  #db     
        blank=True,    #form  
        on_delete=models.SET_NULL
    )
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    processed = models.BooleanField(default=False)
    video = models.ForeignKey(Video, null=True, blank=True, on_delete=models.CASCADE) #Allows us to link an alert to a specific video.
    # camera = models.ForeignKey(Camera,on_delete= models.CASCADE)# used only when we shall be using ipwebcam


class Report(models.Model):
    video = models.ForeignKey(Video,on_delete=models.CASCADE, null=True, blank=True)# nullity is for the sake of reports generated from the streaming cameras without video uploads
    generated_by = models.ForeignKey(User,on_delete=models.CASCADE)
    summary = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)



