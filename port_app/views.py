from django.shortcuts import render,get_object_or_404,redirect
from .forms import Personal_form,update_personal_info,update_skills_form
from .models import Personal,Skill
from django.contrib.auth.decorators import login_required

def home(request):
    personal = Personal.objects.get(user=2)  # Assuming there is one personal info object
    skills = Skill.objects.filter(user=2)
    context = {
        'personal_info': personal,
        'skills': skills,
    }
    return render(request, 'index.html', context)



# def add_personal_information(request):
#     if request.method == 'POST':
#         form = Personal_form(request.POST,request.FILES)
#         if form.is_valid():
#             form.save()
#     form = Personal_form()
#     return render(request,'add_personal_information.html',{'form':form})

@login_required
def update(request,id):
    personal = get_object_or_404(Personal,id =id)
    form = update_personal_info()
    if request.method == 'POST':
        form = update_personal_info(request.POST,request.FILES,instance=personal)
        if form.is_valid():
            form.save()
            return redirect('home')
    return render(request,'update_personal_information.html',{'form':form})



def contact(request):
    personal = Personal.objects.first()
    return render(request,'contact.html',{"personal_info":personal})


@login_required
def update_skills(request,id):
    skill = get_object_or_404(Skill,id =id)
    if request.method == 'POST':
        form = update_skills_form(request.POST,instance=skill)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = update_skills_form()
    return render(request,'update_skill.html',{'skill':skill,'form':form})



@login_required
def add_skill(request):
    if request.method == 'POST':
        form = update_skills_form(request.POST)
        if form.is_valid():
            skill = form.save(commit=False)
            skill.user = request.user
            skill.save()
            return redirect('home')
    else:
        form = update_skills_form()
    return render(request,'add_skill.html',{'form':form})

@login_required
def delete_skill(request, id):
    skill = get_object_or_404(Skill, id=id)
    skill.delete()  # This will delete the skill from the database
    return redirect('home')  # Redirect to the home page after deletion