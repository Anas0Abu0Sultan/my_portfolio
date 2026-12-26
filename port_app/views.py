from django.shortcuts import render,get_object_or_404,redirect
from .forms import Personal_form,update_personal_info,update_skills_form,education_form,Experience_Form,Project_Form,Project_Image_Form,Can_Do_Form,Service_Form
from .models import Personal,Skill,Education,Experience,Project,ProjectImage,Service,Can_Do
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.contrib import messages
from django.contrib.auth import logout
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from smtplib import SMTPException

from .ownership import public_personal
from .forms import ContactForm
from .presentation import build_portfolio_context, decorate_project

def portfolio_context(request, contact_form=None):
    personal = public_personal()
    if personal is None:
        from django.http import Http404
        raise Http404
    context = build_portfolio_context(personal)
    context['is_owner'] = request.user.is_authenticated and request.user.pk == personal.user_id
    from .models import AcademicPage
    context['academic_cross_link'] = AcademicPage.objects.filter(owner_id=personal.user_id, published=True, cross_link=True).exists()
    context['contact_form'] = contact_form if contact_form is not None else ContactForm()
    return context


def home(request):
    return render(request, 'home.html', portfolio_context(request))


def logout_view(request):
    if request.method=='POST':
        logout(request)
        return redirect('home')
    return render(request,'logout_confirm.html')

# def add_personal_information(request):
#     if request.method == 'POST':
#         form = Personal_form(request.POST,request.FILES)
#         if form.is_valid():
#             form.save()
#     form = Personal_form()
#     return render(request,'add_personal_information.html',{'form':form})



def project_detail(request, id):
    project = get_object_or_404(Project.objects.select_related('user').prefetch_related('images'), id=id)
    personal = Personal.objects.filter(user_id=project.user_id).first()
    return render(request, 'projects/project_detail.html', {
        'project': decorate_project(project),
        'personal_info': personal,
        'gallery_images': [image for image in project.images.all() if image.has_image],
        'is_owner': request.user.is_authenticated and request.user.pk == project.user_id,
    })


@login_required
def update(request,id):
    personal = get_object_or_404(Personal,id=id,user=request.user)
    if request.method == 'POST':
        form = update_personal_info(request.POST,request.FILES,instance=personal)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            return redirect('home')
    else:
            form = update_personal_info(instance=personal)
    return render(request,'update_personal_information.html',{'form':form})



# def contact(request):
#     personal = Personal.objects.first()
#     return render(request,'contact.html',{"personal_info":personal})

def contact(request):
    if request.method != 'POST':
        return redirect(reverse('home') + '#contact')
    form = ContactForm(request.POST)
    if form.is_valid():
        data = form.cleaned_data
        try:
            send_mail(
                data['subject'],
                f"Message from {data['name']} project {data['project']} "
                f"({data['email']}, {data['phone']}):\n\n{data['message']}",
                data['email'],
                ['anas227sultan@gmail.com'],
                fail_silently=False,
            )
        except (SMTPException, OSError):
            form.add_error(None, 'Your message could not be sent. Please try again or contact me by email.')
        else:
            messages.success(request, 'Your message has been sent successfully!', extra_tags='contact')
            return redirect(reverse('home') + '#contact')
    return render(request, 'home.html', portfolio_context(request, contact_form=form))


@login_required
def update_skills(request,id):
    skill = get_object_or_404(Skill,id=id,user=request.user)
    if request.method == 'POST':
        form = update_skills_form(request.POST,instance=skill)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            return redirect('home')
    else:
        form = update_skills_form(instance=skill)
    return render(request,'update_skill.html',{'skill':skill,'form':form})



@login_required
def add_skill(request):
    if request.method == 'POST':
        form = update_skills_form(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            return redirect('home')
    else:
        form = update_skills_form()
    return render(request,'add_skill.html',{'form':form})

@login_required
@require_http_methods(['GET','POST'])
def delete_skill(request,id):
    obj=get_object_or_404(Skill,pk=id,user=request.user)
    if request.method=='POST' and request.POST.get('confirm')==str(obj.pk):
        obj.delete()
        return redirect('home')
    return render(request,'confirm_delete.html',{'object':obj,'kind':'skill'})


@login_required
def update_education(request,id):
    education = get_object_or_404(Education,id=id,user=request.user)
    if request.method == 'POST':
        form = education_form(request.POST,instance =education)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            return redirect('home')
        
    else:
        form = education_form(instance=education)
    return render(request,'update_education.html',{'form':form,'education':education})



@login_required
def add_experiance(request):
    form = Experience_Form()
    if request.method=='POST':
        form = Experience_Form(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            return redirect('home')
    return render(request,'add_experience.html',{'form':form})        


@login_required
def update_experience(request,id):
    experiance = get_object_or_404(Experience,id=id,user=request.user)
    if request.method == 'POST':
        form = Experience_Form(request.POST,instance =experiance)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            return redirect('home')
    else:
        form = Experience_Form(instance=experiance)
    return render(request,'update_experience.html',{'form':form})


@login_required
@require_http_methods(['GET','POST'])
def delete_experience(request,id):
    obj=get_object_or_404(Experience,pk=id,user=request.user)
    if request.method=='POST' and request.POST.get('confirm')==str(obj.pk):
        obj.delete()
        return redirect('home')
    return render(request,'confirm_delete.html',{'object':obj,'kind':'experience'})


@login_required
def add_project(request):
    if request.method == 'POST':
        project_form = Project_Form(request.POST, request.FILES)
        if project_form.is_valid():
            project = project_form.save(commit=False)
            project.user = request.user
            from django.db import transaction
            with transaction.atomic():
                project.save()
                if project.cover_image:
                    ProjectImage.objects.create(project=project, image=project.cover_image.name, is_cover=True)
            return redirect('add_project_image',project_id = project.id)  # Redirect to the home page after saving
    else:
        project_form = Project_Form()
    return render(request, 'projects/add_project.html', {
        'project_form': project_form,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def add_project_image(request, project_id):
    return edit_project_media(request, project_id, False)


@login_required
@require_http_methods(['GET', 'POST'])
def update_project(request, id):
    return edit_project_media(request, id, True)


def edit_project_media(request, project_id, edit_fields):
    from django.db import transaction
    from .forms import ProjectImageFormSet
    from .media import schedule_cleanup
    import logging
    project = get_object_or_404(Project, pk=project_id, user=request.user)
    project_form = Project_Form(request.POST or None, request.FILES or None, instance=project) if edit_fields else None
    if project_form:
        project_form.fields.pop('cover_image', None)  # Gallery controls own the cover; legacy covers are referenced by migration 0023.
    formset = ProjectImageFormSet(request.POST if request.method == 'POST' else None, request.FILES or None, instance=project, prefix='images')
    if request.method == 'POST':
        valid_project = project_form.is_valid() if project_form else True
        if formset.is_valid() and valid_project:
            try:
                with transaction.atomic():
                    Project.objects.select_for_update().get(pk=project.pk)
                    expected = {f.instance.pk for f in formset.initial_forms}
                    if set(project.images.values_list('pk', flat=True)) != expected:
                        raise ValueError('Gallery changed during save')
                    if project_form:
                        project_form.save()
                    formset.save()
                    remaining = list(project.images.all())
                    cover = next((im for im in remaining if im.is_cover), remaining[0] if remaining else None)
                    project.images.exclude(pk=cover.pk if cover else None).update(is_cover=False)
                    if cover:
                        project.images.filter(pk=cover.pk).update(is_cover=True)
                    # An untouched historical cover survives an untouched empty gallery.
                    if remaining or formset.deleted_objects:
                        project.cover_image = cover.image.name if cover else ''
                        project.save(update_fields=['cover_image'])
            except Exception:
                logging.getLogger(__name__).exception('Gallery save rolled back')
                if project_form and project_form.instance.cover_image:
                    schedule_cleanup(project_form.instance.cover_image.name)
                for form in formset.forms:
                    for field in ('image', 'thumbnail'):
                        file = getattr(form.instance, field)
                        if file and '/managed/' in file.name:
                            schedule_cleanup(file.name, field)
                for form in formset.forms:
                    image_id = form.data.get(form.add_prefix('id'))
                    saved = project.images.filter(pk=image_id).first() if image_id and str(image_id).isdigit() else None
                    if saved:
                        form.instance.pk = saved.pk
                        form.instance.image = saved.image
                        form.instance.thumbnail = saved.thumbnail
                    else:
                        form.instance.pk = None
                        form.instance.image = ''
                        form.instance.thumbnail = ''
                formset._non_form_errors = formset.error_class(['Save failed; stored images are unchanged. Your text edits are retained below. Re-select new or replacement files and retry.'])
            else:
                messages.success(request, 'Project and screenshots saved.' if edit_fields else 'Screenshots saved.')
                return redirect('update_project' if edit_fields else 'add_project_image', **({'id':project.pk} if edit_fields else {'project_id':project.pk}))
    return render(request, 'projects/project_image_form.html', {'project':project, 'project_form':project_form, 'formset':formset, 'edit_fields':edit_fields})


@login_required
@require_http_methods(['GET', 'POST'])
def delete_project(request, id):
    project = get_object_or_404(Project, pk=id, user=request.user)
    if request.method == 'POST' and request.POST.get('confirm') == str(project.pk):
        from django.db import transaction
        with transaction.atomic():
            project.delete()
        return redirect('home')
    return render(request, 'projects/delete_project.html', {'project':project})


@login_required
def add_service(request):
    form = Service_Form()
    if request.method=='POST':
        form = Service_Form(request.POST)
        if form.is_valid():
            service = form.save(commit=False)
            service.user = request.user
            service.save()
            return redirect('add_can_do',service_id = service.id)
    return render(request,'services/add_service.html',{'form':form})




@login_required
def update_service(request,id):
    service = get_object_or_404(Service,id=id,user=request.user)
    if request.method == 'POST':
        service_form = Service_Form(request.POST, request.FILES,instance = service)
        if service_form.is_valid():
            service_form.save()
            return redirect('home')
    else:
        service_form = Service_Form(instance = service)
    return render(request, 'services/update_service.html', {'service_form': service_form})



@login_required
@require_http_methods(['GET','POST'])
def delete_service(request,id):
    obj=get_object_or_404(Service,pk=id,user=request.user)
    if request.method=='POST' and request.POST.get('confirm')==str(obj.pk):
        obj.delete()
        return redirect('home')
    return render(request,'confirm_delete.html',{'object':obj,'kind':'service'})


@login_required
def add_can_do(request, service_id):
    service = get_object_or_404(Service, id=service_id, user=request.user)
    if request.method == 'POST':
        form = Can_Do_Form(request.POST)
        if form.is_valid():
            can_do = form.save(commit=False)
            can_do.service = service  # Associate with the service
            can_do.save()
            
            # Determine which button was clicked
            action = request.POST.get('action')
            if action == 'submit':
                messages.success(request, "Can Do item added successfully!")
                return redirect('home')  # Redirect to home page
            elif action == 'save_add':
                messages.success(request, "Can Do item added successfully! You can add another one.")
                return redirect('add_can_do', service_id=service.id)  # Redirect back to the same form
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = Can_Do_Form()
    return render(request, 'add_can_do.html', {'form': form, 'service': service})


