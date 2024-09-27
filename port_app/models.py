from django.db import models
from django.contrib.auth.models import User

class Personal(models.Model):
    name = models.CharField(max_length=100)  
    user = models.OneToOneField(User,on_delete=models.CASCADE)
    title = models.CharField(max_length=100)  
    image = models.ImageField(upload_to='images/%y/%m/%d', default='media/Anas.jpeg')
    description = models.TextField()
    email = models.EmailField()
    phone = models.CharField(max_length=13) 
    address = models.CharField(max_length=200)
    date_of_birth = models.DateField()
    freelance = models.CharField(max_length=50) 
    degree = models.CharField(max_length=100)  
    experience = models.CharField(max_length=100)  
    cv = models.FileField(upload_to='cv/', null=True, blank=True)

    def __str__(self):
        return self.name
    

class Skill(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    proficiency = models.IntegerField(help_text="Enter a value between 0 and 100")


    def __str__(self):
        return self.name