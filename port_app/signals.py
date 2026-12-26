from django.db.models.signals import post_delete
from django.dispatch import receiver
from .models import ProjectImage, Project
from .media import schedule_cleanup


@receiver(post_delete, sender=ProjectImage)
def cleanup_deleted_image(sender, instance, **kwargs):
    schedule_cleanup(instance.image.name)
    schedule_cleanup(instance.thumbnail.name, 'thumbnail')


@receiver(post_delete, sender=Project)
def cleanup_deleted_cover(sender, instance, **kwargs):
    schedule_cleanup(instance.cover_image.name)


from .models import AcademicAsset
from .media import schedule_academic_cleanup

@receiver(post_delete,sender=AcademicAsset)
def cleanup_academic_asset(sender,instance,**kwargs):
    schedule_academic_cleanup(instance.file.name)
    schedule_academic_cleanup(instance.thumbnail.name,'academic_thumbnail')
