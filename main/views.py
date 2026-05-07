from django.shortcuts import render

def home(request):
    return render(request, 'home.html')
def services(request):
    return render(request, 'services.html')

def missions(request):
    return render(request, 'missions.html')

def actualites(request):
    return render(request, 'actualites.html')

def contact(request):
    return render(request, 'contact.html')

def financement(request):
    return render(request, 'financement.html')

def clients(request):
    return render(request, 'clients.html')

def mentions(request):
    return render(request, 'mentions.html')

def confidentialite(request):
    return render(request, 'confidentialite.html')