from django.shortcuts import render,get_object_or_404,redirect
from .forms import Personal_form,update_personal_info,update_skills_form,education_form,Experience_Form,Project_Form,Project_Image_Form,Can_Do_Form,Service_Form
from .models import Personal,Skill,Education,Experience,Project,ProjectImage,Service,Can_Do
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.contrib import messages
from django.contrib.auth import logout

def home(request):
    personal = Personal.objects.get(user=2)  # Assuming there is one personal info object
    skills = Skill.objects.filter(user=2)
    education = Education.objects.filter(user = 2)
    experience = Experience.objects.filter(user = 2)
    projects = Project.objects.filter(user = 2)
    services = Service.objects.filter(user = 2)


    context = {
        'personal_info': personal,
        'skills': skills,
        'educations':education,
        'experiences':experience,
        'projects':projects,
        'services':services,
    }
    return render(request, 'home.html', context)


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



def project_detail(request,id):
    project = get_object_or_404(Project,id = id)
    return render(request,'projects/project_detail.html',{'project':project})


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
    if request.method == "POST":
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        project = request.POST.get('project')
        subject = request.POST.get('subject')
        message = request.POST.get('message')

        # Do something with the data (e.g., send an email)
        send_mail(
            subject,
            f"Message from {name} project {project} ({email}, {phone}):\n\n{message}",
            email,  # from
            ['anas227sultan@gmail.com'],  # to
        )

        messages.success(request, "Your message has been sent successfully!")
        return redirect('home')  # Redirect to home page after submission
    
    return render(request, 'home.html')  # Render home page if GET request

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
        
    form = education_form(instance =education)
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
    form = Experience_Form(instance =experiance)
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
#test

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


