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
    about_me = models.CharField(max_length=700,default='about me')

    def __str__(self):
        return self.name
    

class Skill(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    proficiency = models.IntegerField(help_text="Enter a value between 0 and 100")


    def __str__(self):
        return self.name
    

class Education(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)  
    university = models.CharField(max_length=255) 
    start_year = models.IntegerField()  
    graduated_year = models.IntegerField()  
    degree = models.CharField(max_length=100)  # Degree title, e.g., Bachelor's, Master's, etc.
    field_of_study = models.CharField(max_length=100)  # Field of study, e.g., Computer Science, Engineering, etc.
    description = models.TextField(blank=True, null=True)  # Additional description if needed
    gpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.degree} in {self.field_of_study} from {self.university}"
    
class Work(models.Model):
    title = models.CharField(max_length=500)
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    start_year = models.DateField() 
    done_year = models.DateField()
    description = models.TextField()

    class Meta:
        abstract = True

class Project(Work):
    cover_image = models.ImageField(upload_to='images/projects_images/%y/%m/%d', blank=True, null=True)  # Main image
    in_type = models.CharField(max_length=255,default='Django')

    class Meta:
        ordering = ['-start_year']  # Order by start_year descending

class ProjectImage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='images/projects_images/%y/%m/%d', blank=True)

    def __str__(self):
        return f"Image for project {self.project.title}"

class Experience(Work):
    company_name = models.CharField(max_length=255)  # Add relevant field for experience
    position = models.CharField(max_length=255)
    location = models.CharField(max_length=255)
    link = models.CharField(max_length=500,blank=True,null=True)

    class Meta:
        ordering = ['-start_year']  # Order by start_year descending

    def __str__(self):
        return f"{self.position} at {self.company_name}"
    
class Service(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='services')  # Added related_name for reverse lookup
    name = models.CharField(max_length=255)
    description = models.TextField(max_length=1000)  # Changed to TextField for better handling of larger text

    def __str__(self):
        return self.name 


class Can_Do(models.Model):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='can_do_items')  # Added related_name for reverse lookup
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name 