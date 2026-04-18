from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render


@login_required
def front(request, *args, **kwargs):
    return render(request, "frontend.html")
