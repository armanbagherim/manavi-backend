from django.urls import path

from .views import (
    DonationCampaignDetailView,
    DonationCampaignListView,
    DonationCreateView,
    DonationListView,
    EventAttendeesView,
    EventCheckInView,
    EventDetailView,
    EventListView,
    EventPageHeroView,
    EventRegisterView,
    EventSeatsView,
    GratitudePostCreateView,
    GratitudePostListView,
    GratitudeReactionView,
    GratitudeReplyListCreateView,
    GratitudeRepostView,
    MyGratitudePostsView,
    MySessionsView,
    MyTicketsView,
    OnlineSessionListView,
    SessionRegisterView,
)

app_name = "community"

urlpatterns = [
    # Online sessions
    path("sessions/", OnlineSessionListView.as_view(), name="session-list"),
    path("sessions/<int:pk>/register/", SessionRegisterView.as_view(), name="session-register"),
    path("sessions/my/", MySessionsView.as_view(), name="my-sessions"),
    # Gratitude wall
    path("gratitude-wall/", GratitudePostListView.as_view(), name="gratitude-list"),
    path("gratitude-wall/create/", GratitudePostCreateView.as_view(), name="gratitude-create"),
    path("gratitude-wall/my/", MyGratitudePostsView.as_view(), name="gratitude-my"),
    path("gratitude-wall/<int:pk>/react/", GratitudeReactionView.as_view(), name="gratitude-react"),
    path("gratitude-wall/<int:pk>/repost/", GratitudeRepostView.as_view(), name="gratitude-repost"),
    path("gratitude-wall/<int:pk>/replies/", GratitudeReplyListCreateView.as_view(), name="gratitude-replies"),
    # Donations
    path("donations/", DonationListView.as_view(), name="donation-list"),
    path("donations/create/", DonationCreateView.as_view(), name="donation-create"),
    path("donation-campaigns/", DonationCampaignListView.as_view(), name="donation-campaign-list"),
    path("donation-campaigns/<int:pk>/", DonationCampaignDetailView.as_view(), name="donation-campaign-detail"),
    # Events
    path("event-page-hero/", EventPageHeroView.as_view(), name="event-page-hero"),
    path("events/", EventListView.as_view(), name="event-list"),
    path("events/check-in/", EventCheckInView.as_view(), name="event-check-in"),
    path("events/<int:pk>/", EventDetailView.as_view(), name="event-detail"),
    path("events/<int:pk>/register/", EventRegisterView.as_view(), name="event-register"),
    path("events/<int:pk>/seats/", EventSeatsView.as_view(), name="event-seats"),
    path("events/<int:pk>/attendees/", EventAttendeesView.as_view(), name="event-attendees"),
    path("events/my-tickets/", MyTicketsView.as_view(), name="my-tickets"),
]
