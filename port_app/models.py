from django.db import models
from uuid import uuid4
from django.contrib.auth.models import User
from .media import unique_image_key, validate_screenshot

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
    cover_image = models.ImageField(upload_to=unique_image_key, blank=True, null=True, validators=[validate_screenshot])  # Main image
    in_type = models.CharField(max_length=255,default='Django')

    class Meta:
        ordering = ['-start_year']  # Order by start_year descending

    def save(self, *args, **kwargs):
        from .media import schedule_cleanup
        old = type(self).objects.filter(pk=self.pk).values_list('cover_image', flat=True).first() if self.pk else None
        super().save(*args, **kwargs)
        if old and old != self.cover_image.name:
            schedule_cleanup(old)

    @property
    def display_cover(self):
        from .media import available_file
        if not available_file(self.cover_image):
            return None
        cover = self.images.filter(image=self.cover_image.name).first() if self.cover_image else None
        return cover.thumbnail if cover and cover.thumbnail else self.cover_image

class ProjectImage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=unique_image_key, blank=True, validators=[validate_screenshot])
    thumbnail = models.ImageField(upload_to=unique_image_key, blank=True, editable=False)
    caption = models.CharField(max_length=240, blank=True)
    alt_text = models.CharField(max_length=240, blank=True)
    position = models.PositiveIntegerField(default=0)
    is_cover = models.BooleanField(default=False)

    class Meta:
        ordering = ['position', 'pk']

    def save(self, *args, **kwargs):
        from .media import thumbnail, schedule_cleanup
        old = type(self).objects.filter(pk=self.pk).first() if self.pk else None
        changed = self.image and (not old or old.image.name != self.image.name)
        super().save(*args, **kwargs)
        if changed:
            self.thumbnail.save('thumbnail.webp', thumbnail(self.image), save=False)
            super().save(update_fields=['thumbnail'])
            if old:
                schedule_cleanup(old.image.name)
                schedule_cleanup(old.thumbnail.name, 'thumbnail')

    @property
    def has_image(self):
        from .media import available_file
        return available_file(self.image)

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

class MediaCleanup(models.Model):
    name = models.CharField(max_length=500)
    field = models.CharField(max_length=20, default='image')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['name', 'field'], name='unique_media_cleanup')]


class AcademicPage(models.Model):
    owner = models.OneToOneField(User, on_delete=models.CASCADE)
    editorial = models.JSONField(default=dict,blank=True)
    year = models.CharField(max_length=20, default='2027–28')
    lead_en = models.TextField(blank=True)
    lead_ar = models.TextField(blank=True)
    request_en = models.CharField(max_length=240, default='Help me build better health information systems')
    request_ar = models.CharField(max_length=240, default='أطمح إلى تطوير نظم معلومات صحية أفضل')
    description_en = models.CharField(max_length=300, default='My academic journey, university offers and request for master’s sponsorship.')
    description_ar = models.CharField(max_length=300, default='مسيرتي الأكاديمية وعروض القبول الجامعي وطلبي لدعم دراسة الماجستير.')
    cross_link = models.BooleanField(default=False)
    published = models.BooleanField(default=False, editable=False)
    snapshot = models.JSONField(default=dict, blank=True, editable=False)
    published_at = models.DateTimeField(null=True, blank=True, editable=False)
    revision = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        permissions = [('publish_public_evidence', 'Can approve redacted evidence for public academic pages')]


class AcademicEntry(models.Model):
    KINDS = [('chapter','Story chapter'),('offer','University offer'),('cost','Funding cost'),('award','Funding award'),('evidence','Academic evidence'),('work','Professional experience'),('project','Selected project'),('goal','Future work'),('contact','Contact action'),('commitment','Accountability commitment')]
    page = models.ForeignKey(AcademicPage,on_delete=models.CASCADE,related_name='entries')
    key = models.CharField(max_length=80)
    kind = models.CharField(max_length=20,choices=KINDS)
    position = models.PositiveIntegerField(default=0)
    hidden = models.BooleanField(default=False)
    title_en = models.CharField(max_length=250,blank=True)
    title_ar = models.CharField(max_length=250,blank=True)
    subtitle_en = models.CharField(max_length=250,blank=True)
    subtitle_ar = models.CharField(max_length=250,blank=True)
    body_en = models.TextField(blank=True)
    body_ar = models.TextField(blank=True)
    status = models.CharField(max_length=20,blank=True,choices=[('','—'),('conditional','Conditional'),('unconditional','Unconditional'),('application','Application'),('estimate','Estimate'),('confirmed','Confirmed')])
    programme = models.ForeignKey('self',on_delete=models.SET_NULL,null=True,blank=True,related_name='funding_items')
    amount = models.DecimalField(max_digits=12,decimal_places=2,null=True,blank=True)
    currency = models.CharField(max_length=3,blank=True)
    period = models.CharField(max_length=100,blank=True)
    category = models.CharField(max_length=20,blank=True,choices=[('','Unrestricted / unspecified'),('tuition','Tuition'),('living','Living expenses'),('travel','Travel'),('visa','Visa'),('other','Other')])
    source = models.URLField(blank=True)
    checked_on = models.DateField(null=True,blank=True)
    logo = models.ForeignKey('AcademicAsset',on_delete=models.SET_NULL,null=True,blank=True,related_name='university_offers')
    country_en = models.CharField(max_length=160,blank=True)
    country_ar = models.CharField(max_length=160,blank=True)
    intake = models.CharField(max_length=100,blank=True)
    document_cover = models.ForeignKey('AcademicAsset',on_delete=models.SET_NULL,null=True,blank=True,related_name='document_covers')
    budget_complete = models.BooleanField(default=False,help_text='Offer only: all relevant costs, periods, currencies and funding restrictions have been checked.')
    project = models.ForeignKey(Project,on_delete=models.SET_NULL,null=True,blank=True)
    experience = models.ForeignKey(Experience,on_delete=models.SET_NULL,null=True,blank=True)
    education = models.ForeignKey(Education,on_delete=models.SET_NULL,null=True,blank=True)
    asset = models.ForeignKey('AcademicAsset',on_delete=models.SET_NULL,null=True,blank=True,related_name='entries_using')

    class Meta:
        ordering = ['position','pk']
        constraints = [models.UniqueConstraint(fields=['page','key'],name='unique_academic_entry')]

    def __str__(self):
        return self.title_en or self.key


from .academic_storage import evidence_storage, evidence_key


class AcademicAsset(models.Model):
    transfer_key = models.UUIDField(default=uuid4,unique=True,editable=False)
    page = models.ForeignKey(AcademicPage,on_delete=models.CASCADE,related_name='assets')
    label = models.CharField(max_length=200)
    file = models.FileField(storage=evidence_storage,upload_to=evidence_key)
    kind = models.CharField(max_length=20,choices=[('image','Story image'),('offer','Redacted offer'),('cv','Academic CV'),('document','Supporting document'),('portrait','Academic portrait')])
    alt_en = models.CharField(max_length=240,blank=True)
    alt_ar = models.CharField(max_length=240,blank=True)
    thumbnail = models.FileField(storage=evidence_storage,upload_to=evidence_key,blank=True,editable=False)
    content_type = models.CharField(max_length=80,blank=True,editable=False)
    approved = models.BooleanField(default=False)

    def __str__(self):
        return self.label


class AcademicImage(models.Model):
    entry = models.ForeignKey(AcademicEntry,on_delete=models.CASCADE,related_name='gallery')
    asset = models.ForeignKey(AcademicAsset,on_delete=models.PROTECT)
    position = models.PositiveIntegerField(default=0)
    caption_en = models.CharField(max_length=240,blank=True)
    caption_ar = models.CharField(max_length=240,blank=True)

    class Meta:
        ordering=['position','pk']
