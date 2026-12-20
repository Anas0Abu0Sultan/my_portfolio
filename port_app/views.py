from django.shortcuts import render,get_object_or_404,redirect
from .forms import Personal_form,update_personal_info,update_skills_form,education_form,Experience_Form,Project_Form,Project_Image_Form,Can_Do_Form,Service_Form
from .models import Personal,Skill,Education,Experience,Project,ProjectImage,Service,Can_Do
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.contrib import messages
from django.contrib.auth import logout
from django.urls import reverse
from smtplib import SMTPException

from .forms import ContactForm
from .presentation import build_portfolio_context, decorate_project

def portfolio_context(request, contact_form=None):
    personal = get_object_or_404(Personal, user_id=2)
    context = build_portfolio_context(personal)
    context['is_owner'] = request.user.is_authenticated and request.user.pk == personal.user_id
    context['contact_form'] = contact_form if contact_form is not None else ContactForm()
    return context


def home(request):
    return render(request, 'home.html', portfolio_context(request))


def logout_view(request):
    logout(request)
    return redirect('home')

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
        'gallery_images': [image for image in project.images.all() if image.image],
        'is_owner': request.user.is_authenticated and request.user.pk == project.user_id,
    })


@login_required
def update(request,id):
    personal = get_object_or_404(Personal,id =id)
    if request.method == 'POST':
        form = update_personal_info(request.POST,request.FILES,instance=personal)
        if form.is_valid():
            form.save()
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
    skill = get_object_or_404(Skill,id =id)
    if request.method == 'POST':
        form = update_skills_form(request.POST,instance=skill)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = update_skills_form(instance=skill)
    return render(request,'update_skill.html',{'skill':skill,'form':form})



@login_required
def add_skill(request):
    if request.method == 'POST':
        form = update_skills_form(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = update_skills_form()
    return render(request,'add_skill.html',{'form':form})

@login_required
def delete_skill(request, id):
    skill = get_object_or_404(Skill, id=id)
    skill.delete()  # This will delete the skill from the database
    return redirect('home')  # Redirect to the home page after deletion



@login_required
def update_education(request,id):
    education = get_object_or_404(Education,id =id)
    if request.method == 'POST':
        form = education_form(request.POST,instance =education)
        if form.is_valid():
            form.save()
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
            form.save()
            return redirect('home')
    return render(request,'add_experience.html',{'form':form})        


@login_required
def update_experience(request,id):
    experiance = get_object_or_404(Experience,id =id)
    if request.method == 'POST':
        form = Experience_Form(request.POST,instance =experiance)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = Experience_Form(instance=experiance)
    return render(request,'update_experience.html',{'form':form})


@login_required
def delete_experience(request,id):
    experiance = get_object_or_404(Experience,id =id)
    experiance.delete()
    return redirect('home')
    


@login_required
def add_project(request):
    if request.method == 'POST':
        project_form = Project_Form(request.POST, request.FILES)
        if project_form.is_valid():
            project = project_form.save()
            return redirect('add_project_image',project_id = project.id)  # Redirect to the home page after saving
    else:
        project_form = Project_Form()
    return render(request, 'projects/add_project.html', {
        'project_form': project_form,
    })


@login_required
def add_project_image(request,project_id):
    project = get_object_or_404(Project, id=project_id)
    if request.method == 'POST':
        project_image_form = Project_Image_Form(request.POST, request.FILES)
        if project_image_form.is_valid():
            project_image = project_image_form.save(commit=False)
            project_image.project = project
            project_image.save()
            return redirect('add_project_image', project_id=project_id)
    else:
        project_image_form = Project_Image_Form()
    return render(request, 'projects/project_image_form.html', {
        'project_image_form': project_image_form,
        'project': project,
    })





@login_required
def update_project(request,id):
    projcet = get_object_or_404(Project,id=id)
    if request.method == 'POST':
        project_form = Project_Form(request.POST, request.FILES,instance = projcet)
        if project_form.is_valid():
            project_form.save()
            return redirect('home')
    else:
        project_form = Project_Form(instance = projcet)
    return render(request, 'projects/update_project.html', {'project_form': project_form})




@login_required
def delete_project(request, id):
    project = get_object_or_404(Project, id=id)
    project.delete()  # This will delete the skill from the database
    return redirect('home')  # Redirect to the home page after deletion

@login_required
def add_service(request):
    form = Service_Form()
    if request.method=='POST':
        form = Service_Form(request.POST)
        if form.is_valid():
            service = form.save()
            return redirect('add_can_do',service_id = service.id)
    return render(request,'services/add_service.html',{'form':form})




@login_required
def update_service(request,id):
    service = get_object_or_404(Service,id=id)
    if request.method == 'POST':
        service_form = Service_Form(request.POST, request.FILES,instance = service)
        if service_form.is_valid():
            service_form.save()
            return redirect('home')
    else:
        service_form = Service_Form(instance = service)
    return render(request, 'services/update_service.html', {'service_form': service_form})



@login_required
def delete_service(request, id):
    service = get_object_or_404(Service, id=id)
    service.delete()  # This will delete the skill from the database
    return redirect('home')  # Redirect to the home page after deletion

# @login_required
# def add_can_do(request, service_id):
#     service = get_object_or_404(Service, id=service_id)
#     if request.method == 'POST':
#         form = Can_Do_Form(request.POST)
#         if form.is_valid():
#             can_do = form.save(commit=False)
#             can_do.service = service  # Associate with the service
#             can_do.save()
#             return redirect('home')  # Redirect to home or another appropriate page
#     else:
#         form = Can_Do_Form()
#     return render(request, 'add_can_do.html', {'form': form, 'service': service})


@login_required
def add_can_do(request, service_id):
    service = get_object_or_404(Service, id=service_id)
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


