from django.db import transaction
from django.db.models.signals import post_delete, post_save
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

@receiver(post_save, sender=AcademicAsset)
def preview_reviewed_pdf(sender, instance, raw=False, using='default', **kwargs):
    from .academic_previews import generate_pdf_preview, is_pdf
    if not raw and instance.approved and is_pdf(instance):
        # Rollbacks must not create derivatives; generation failure leaves the PDF intact.
        transaction.on_commit(lambda: generate_pdf_preview(instance.pk, using), using=using, robust=True)

@receiver(post_delete,sender=AcademicAsset)
def cleanup_academic_asset(sender,instance,**kwargs):
    schedule_academic_cleanup(instance.file.name)
    schedule_academic_cleanup(instance.thumbnail.name,'academic_thumbnail')
