from django.contrib import admin
from .models import Personal,Skill,Education,Project,Experience,ProjectImage

admin.site.register(Personal)
admin.site.register(Skill)
admin.site.register(Education)
admin.site.register(Project)
admin.site.register(Experience)
admin.site.register(ProjectImage)


# @admin.register(Project)
# class Project_Admin(admin.ModelAdmin):
#     list_display = ['title', 'description']
#     list_filter = ['user']
#     search_fields = ['title', 'description']

