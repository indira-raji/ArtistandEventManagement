from datetime import time
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import (
    Artist,
    ArtistPortfolio,
    EventBooking,
    EventCategory,
    EventManagement,
    EventPackage,
    EventService,
    EventType,
    UserAccount,
)


class CoreFlowTests(TestCase):
    def setUp(self):
        self.customer = UserAccount.objects.create(
            name="Customer", email="customer@example.com", password="unused", usertype="user"
        )
        self.provider_user = UserAccount.objects.create(
            name="Provider", email="provider@example.com", password="unused", usertype="event"
        )
        self.company = EventManagement.objects.create(
            user=self.provider_user, team_name="Bright Events", owner_name="Owner",
            email="owner@example.com", phone="9999999999", address="Main Street", city="Delhi",
        )
        category = EventCategory.objects.create(name="Celebrations")
        event_type = EventType.objects.create(title="Wedding", category=category)
        service = EventService.objects.create(company=self.company, event_type=event_type)
        self.package = EventPackage.objects.create(
            service=service, event_type=event_type, package_type="Gold",
            package_name="Wedding Gold", price=Decimal("25000.00"),
        )

    def login_as(self, account):
        session = self.client.session
        session["user_id"] = account.id
        session["user_type"] = account.usertype
        session.save()

    def test_public_pages_render(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("package-detail", args=[self.package.id])).status_code, 200)

    def test_event_booking_creates_a_pending_booking(self):
        self.login_as(self.customer)
        response = self.client.post(reverse("book-event", args=[self.package.id]), {
            "phone": "8888888888", "event_date": "2030-01-01", "location": "Mumbai",
        })
        self.assertRedirects(response, reverse("user-booking-history"))
        booking = EventBooking.objects.get()
        self.assertEqual(booking.user, self.customer)
        self.assertEqual(booking.company, self.company)
        self.assertEqual(booking.amount, self.package.price)
        self.assertEqual(booking.status, "pending")

    def test_role_protection_and_unregistered_event_redirect(self):
        self.assertRedirects(self.client.get(reverse("event_dashboard")), reverse("login"))
        unregistered = UserAccount.objects.create(
            name="New Provider", email="new-provider@example.com", password="unused", usertype="event"
        )
        self.login_as(unregistered)
        self.assertRedirects(self.client.get(reverse("event_dashboard")), reverse("event_register"))

    def test_rejected_artist_page_and_post_only_deletion(self):
        artist_user = UserAccount.objects.create(
            name="Artist", email="artist@example.com", password="unused", usertype="artist"
        )
        artist = Artist.objects.create(
            user=artist_user, status="rejected", full_name="Artist Name", stage_name="Stage",
            email="artist@example.com", phone="7777777777", artist_type="Singer", languages="English",
            experience=1, previous_events=1, skills="Music", price_start=Decimal("100"),
            price_end=Decimal("200"), travel_charge=Decimal("0"), available_city="Delhi",
            available_days="Weekends", time_start=time(9), time_end=time(17), bio="Bio", profile_image="profile.jpg",
        )
        portfolio = ArtistPortfolio.objects.create(artist=artist, image="portfolio.jpg")
        self.login_as(artist_user)
        self.assertEqual(self.client.get(reverse("artist_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("delete_portfolio", args=[portfolio.id])).status_code, 405)
