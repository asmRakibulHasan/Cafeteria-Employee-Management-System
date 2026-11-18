from django.http import HttpResponse


def home(request):
    return HttpResponse("Cafeteria Employee Management System is working!")
