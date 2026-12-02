from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import DailyNote


class DailyNotePersistenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="calendar-user", password="SafePassword123!")
        self.client.force_login(self.user)

    def test_create_note_is_saved_and_loaded_by_calendar(self):
        response = self.client.post(
            reverse("create_daily_note"),
            data='{"date":"2026-11-11","text":"Persist this note","color":"#e53935"}',
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        note_id = response.json()["id"]
        self.assertTrue(DailyNote.objects.filter(pk=note_id).exists())
        self.assertEqual(DailyNote.objects.get(pk=note_id).user, self.user)

        calendar_response = self.client.get(reverse("daily_notes_monthly"))
        self.assertContains(calendar_response, "Persist this note")

        delete_response = self.client.post(
            reverse("delete_daily_note", args=[note_id])
        )

        self.assertEqual(delete_response.status_code, 204)
        self.assertFalse(DailyNote.objects.filter(pk=note_id).exists())

    def test_invalid_note_is_not_saved(self):
        response = self.client.post(
            reverse("create_daily_note"),
            data='{"date":"2026-11-11","text":" ","color":"#e53935"}',
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(DailyNote.objects.count(), 0)

    def test_calendar_loads_notes_for_requested_year(self):
        DailyNote.objects.create(
            user=self.user,
            note_date="2027-01-03",
            note_text="Next year's note",
            color="#e53935",
        )
        DailyNote.objects.create(
            user=self.user,
            note_date="2026-01-03",
            note_text="Prior year's note",
            color="#fb8c00",
        )

        response = self.client.get(
            reverse("daily_notes_monthly"),
            {"year": "2027"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Next year's note")
        self.assertNotContains(response, "Prior year's note")
        self.assertContains(response, "let year = 2027")

    def test_notes_can_be_created_and_deleted_outside_2026(self):
        response = self.client.post(
            reverse("create_daily_note"),
            data='{"date":"2027-01-03","text":"Future note","color":"#e53935"}',
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        note_id = response.json()["id"]
        self.assertEqual(
            self.client.post(reverse("delete_daily_note", args=[note_id])).status_code,
            204,
        )

    def test_calendar_and_note_endpoints_require_login(self):
        self.client.logout()

        calendar_response = self.client.get(reverse("daily_notes_monthly"))
        create_response = self.client.post(
            reverse("create_daily_note"),
            data='{"date":"2026-11-11","text":"Private","color":"#e53935"}',
            content_type="application/json",
        )

        self.assertRedirects(
            calendar_response,
            f"{reverse('auth_page')}?next=%2Fproject1%2Fdaily-notes-monthly%2F",
        )
        self.assertRedirects(
            create_response,
            f"{reverse('auth_page')}?next=%2Fproject1%2Fdaily-notes%2F",
        )

    def test_users_only_see_and_delete_their_own_notes(self):
        other_user = User.objects.create_user(username="other", password="SafePassword123!")
        private_note = DailyNote.objects.create(
            user=other_user,
            note_date="2026-11-11",
            note_text="Other user's private note",
            color="#e53935",
        )
        own_note = DailyNote.objects.create(
            user=self.user,
            note_date="2026-11-11",
            note_text="My private note",
            color="#e53935",
        )

        calendar_response = self.client.get(reverse("daily_notes_monthly"))
        delete_response = self.client.post(
            reverse("delete_daily_note", args=[private_note.pk])
        )

        self.assertContains(calendar_response, "My private note")
        self.assertNotContains(calendar_response, "Other user's private note")
        self.assertEqual(delete_response.status_code, 404)
        self.assertTrue(DailyNote.objects.filter(pk=private_note.pk).exists())
        self.assertTrue(DailyNote.objects.filter(pk=own_note.pk).exists())

    def test_combined_auth_page_signs_up_and_logs_in(self):
        self.client.logout()
        auth_page_response = self.client.get(reverse("auth_page"))
        self.assertContains(auth_page_response, "Log in")
        self.assertContains(auth_page_response, "Sign up")

        response = self.client.post(
            reverse("auth_page"),
            {
                "action": "signup",
                "username": "new-user",
                "email": "new@example.com",
                "password1": "Cobalt^River_92Sparrow",
                "password2": "Cobalt^River_92Sparrow",
                "next": "https://example.invalid/",
            },
        )

        self.assertRedirects(response, reverse("daily_notes_monthly"))
        self.assertTrue(User.objects.filter(username="new-user").exists())
        self.assertEqual(self.client.get(reverse("daily_notes_monthly")).status_code, 200)

    def test_existing_user_can_log_in_from_combined_auth_page(self):
        self.client.logout()
        response = self.client.post(
            reverse("auth_page"),
            {
                "action": "login",
                "username": "calendar-user",
                "password": "SafePassword123!",
            },
        )

        self.assertRedirects(response, reverse("daily_notes_monthly"))
        self.assertEqual(self.client.get(reverse("daily_notes_monthly")).status_code, 200)
