from django.contrib import admin
from .models import Personal,Skill,Education,Project,Experience,ProjectImage,Can_Do,Service

admin.site.register(Personal)
admin.site.register(Skill)
admin.site.register(Education)
admin.site.register(Project)
admin.site.register(Experience)
admin.site.register(ProjectImage)
admin.site.register(Service)
admin.site.register(Can_Do)



# @admin.register(Project)
# class Project_Admin(admin.ModelAdmin):
#     list_display = ['title', 'description']
#     list_filter = ['user']
#     search_fields = ['title', 'description']


# The dashboard is the primary editor; the same ID-bound controls also serve admin.
from .forms import Project_Image_Form, ScopedImageFormSet
from django.core.exceptions import PermissionDenied


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    form = Project_Image_Form
    formset = ScopedImageFormSet
    extra = 1
    max_num = 30


class OwnedAdmin(admin.ModelAdmin):
    def formfield_for_foreignkey(self,field,request,**kwargs):
        if field.name=='user' and not request.user.is_superuser:
            from django.contrib.auth import get_user_model
            kwargs['queryset']=get_user_model().objects.filter(pk=request.user.pk)
        return super().formfield_for_foreignkey(field,request,**kwargs)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(user=request.user)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or request.user.is_superuser or obj.user_id == request.user.pk)

    def has_delete_permission(self, request, obj=None):
        return self.has_change_permission(request, obj) and super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            obj.user = request.user
        super().save_model(request, obj, form, change)


class ProjectAdmin(OwnedAdmin):
    inlines = [ProjectImageInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        project = form.instance
        if not project.images.exists() and project.cover_image and not any(fs.deleted_objects for fs in formsets):
            ProjectImage.objects.create(project=project,image=project.cover_image.name,is_cover=True)
        images = list(project.images.all())
        cover = next((im for im in images if im.is_cover), images[0] if images else None)
        if cover:
            project.images.exclude(pk=cover.pk).update(is_cover=False)
            project.images.filter(pk=cover.pk).update(is_cover=True)
        project.cover_image = cover.image.name if cover else ''
        project.save(update_fields=['cover_image'])


admin.site.unregister(Project)
admin.site.unregister(ProjectImage)
admin.site.register(Project, ProjectAdmin)
# Individual image editing goes through its parent to enforce scoping and cover updates.

from django import forms
from .media import validate_screenshot


def normalize_cover(project):
    images=list(project.images.all())
    cover=next((im for im in images if im.is_cover),images[0] if images else None)
    project.images.exclude(pk=cover.pk if cover else None).update(is_cover=False)
    if cover:project.images.filter(pk=cover.pk).update(is_cover=True)
    project.cover_image=cover.image.name if cover else ''
    project.save(update_fields=['cover_image'])


class AdminImageForm(forms.ModelForm):
    class Meta:
        model=ProjectImage
        fields=['project','image','caption','alt_text','position','is_cover']
        widgets={'image':forms.FileInput()}

    def clean(self):
        data=super().clean()
        project=data.get('project') or (self.instance.project if self.instance.pk else None)
        if project and not self.instance.pk and project.images.count()>=30:
            self.add_error('image','Maximum 30 screenshots per project.')
        return data


@admin.register(ProjectImage)
class ProjectImageAdmin(admin.ModelAdmin):
    form=AdminImageForm

    def get_queryset(self, request):
        qs=super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(project__user=request.user)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request,obj) and (obj is None or request.user.is_superuser or obj.project.user_id==request.user.pk)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request,obj) and self.has_change_permission(request,obj)

    def get_readonly_fields(self,request,obj=None):
        return ['project'] if obj else []

    def formfield_for_foreignkey(self,db_field,request,**kwargs):
        if db_field.name=='project' and not request.user.is_superuser:
            kwargs['queryset']=Project.objects.filter(user=request.user)
        return super().formfield_for_foreignkey(db_field,request,**kwargs)

    def save_model(self,request,obj,form,change):
        if not request.user.is_superuser and obj.project.user_id!=request.user.pk:raise PermissionDenied
        super().save_model(request,obj,form,change)
        if obj.is_cover:obj.project.images.exclude(pk=obj.pk).update(is_cover=False)
        normalize_cover(obj.project)

    def delete_model(self,request,obj):
        project=obj.project
        super().delete_model(request,obj)
        normalize_cover(project)

    def delete_queryset(self,request,queryset):
        projects=list(Project.objects.filter(images__in=queryset).distinct())
        super().delete_queryset(request,queryset)
        for project in projects:normalize_cover(project)

# Model permissions alone do not grant staff authority over another owner's records.

for model in (Personal,Skill,Education,Experience,Service):
    admin.site.unregister(model)
    admin.site.register(model,OwnedAdmin)


class CanDoAdmin(admin.ModelAdmin):
    def get_queryset(self,request):
        qs=super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(service__user=request.user)

    def has_change_permission(self,request,obj=None):
        return super().has_change_permission(request,obj) and (obj is None or request.user.is_superuser or obj.service.user_id==request.user.pk)

    def has_delete_permission(self,request,obj=None):
        return super().has_delete_permission(request,obj) and self.has_change_permission(request,obj)

    def formfield_for_foreignkey(self,field,request,**kwargs):
        if field.name=='service' and not request.user.is_superuser:kwargs['queryset']=Service.objects.filter(user=request.user)
        return super().formfield_for_foreignkey(field,request,**kwargs)


admin.site.unregister(Can_Do)
admin.site.register(Can_Do,CanDoAdmin)
