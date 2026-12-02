import json
import os
import re
from datetime import date

from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from openpyxl.reader.excel import load_workbook
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import DailyNote
from .forms import MyForm, CreateNewBillFile, SignUpForm
base_path = os.path.dirname(os.path.abspath(__file__))
# print("Base Path - " + base_path)


def auth_page(request):
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = ""

    if request.user.is_authenticated:
        return redirect(next_url or "daily_notes_monthly")

    active_form = (
        "signup"
        if request.method == "POST" and request.POST.get("action") == "signup"
        else "login"
    )
    login_form = AuthenticationForm(request=request)
    signup_form = SignUpForm()

    if request.method == "POST":
        if active_form == "signup":
            signup_form = SignUpForm(request.POST)
            if signup_form.is_valid():
                user = signup_form.save()
                login(request, user)
                return redirect(next_url or "daily_notes_monthly")
        else:
            login_form = AuthenticationForm(request=request, data=request.POST)
            if login_form.is_valid():
                login(request, login_form.get_user())
                return redirect(next_url or "daily_notes_monthly")

    return render(
        request,
        "auth.html",
        {
            "login_form": login_form,
            "signup_form": signup_form,
            "active_form": active_form,
            "next": next_url,
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    return redirect("auth_page")


@login_required
def daily_notes_Monthly(request):
    year_value = request.GET.get("year", "2026")
    try:
        calendar_year = int(year_value)
    except (TypeError, ValueError):
        return HttpResponseBadRequest("A valid calendar year is required.")

    if not 1 <= calendar_year <= 9999:
        return HttpResponseBadRequest("Calendar year must be between 1 and 9999.")

    notes = [
        {
            "id": note.pk,
            "date": note.note_date.isoformat(),
            "text": note.note_text,
            "color": note.color,
        }
        for note in DailyNote.objects.filter(
            user=request.user,
            note_date__year=calendar_year,
        )
    ]
    return render(
        request,
        'MonthlyClanderNov2026.html',
        {"notes": notes, "calendar_year": calendar_year},
    )


@require_POST
@login_required
def create_daily_note(request):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Request body must be valid JSON."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "Request body must be a JSON object."}, status=400)

    note_date_value = payload.get("date")
    note_text = payload.get("text")
    color = payload.get("color")
    if not isinstance(note_date_value, str):
        return JsonResponse({"error": "A valid note date is required."}, status=400)

    try:
        note_date = date.fromisoformat(note_date_value)
    except ValueError:
        return JsonResponse({"error": "A valid note date is required."}, status=400)

    if not isinstance(note_text, str) or not note_text.strip():
        return JsonResponse({"error": "Note text cannot be empty."}, status=400)
    if not isinstance(color, str):
        return JsonResponse({"error": "A valid note color is required."}, status=400)

    note = DailyNote(
        user=request.user,
        note_date=note_date,
        note_text=note_text.strip(),
        color=color,
    )
    try:
        note.full_clean()
    except ValidationError as error:
        return JsonResponse({"error": "; ".join(error.messages)}, status=400)

    note.save()
    return JsonResponse(
        {
            "id": note.pk,
            "date": note.note_date.isoformat(),
            "text": note.note_text,
            "color": note.color,
        },
        status=201,
    )


@require_POST
@login_required
def delete_daily_note(request, note_id):
    note = get_object_or_404(DailyNote, pk=note_id, user=request.user)
    note.delete()
    return HttpResponse(status=204)
