from django.shortcuts import render
from .forms import Personal_form
from .models import Personal,Skill

def home(request):
    personal = Personal.objects.first()  # Assuming there is one personal info object
    skills = Skill.objects.all()
    context = {
        'personal_info': personal,
        'skills': skills,
    }
    return render(request, 'index.html', context)



def add_personal_information(request):
    if request.method == 'POST':
        form = Personal_form(request.POST,request.FILES)
        if form.is_valid():
            form.save()
    form = Personal_form()
    return render(request,'add_personal_information.html',{'form':form})



def contact(request):
    personal = Personal.objects.first()
    return render(request,'contact.html',{"personal_info":personal})