from django.templatetags.static import static
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

from core.permissions import (
    has_any_group_access,
    is_superuser_only,
    is_superuser_or_teacher,
    is_superuser_or_writer,
)

UNFOLD = {
    "DASHBOARD_CALLBACK": "apps.dashboard.views.dashboard_callback",
    "ENVIRONMENT": "apps.dashboard.utils.environment_callback",
    "COLORS": {
        "primary": {
            "50": "240 253 250",  # Very light teal
            "100": "204 251 241",  # Light teal
            "200": "153 246 228",  # Medium light teal
            "300": "94 234 212",  # Medium teal
            "400": "45 212 191",  # Teal
            "500": "20 184 166",  # Primary teal (matches frontend)
            "600": "13 148 136",  # Darker teal
            "700": "15 118 110",  # Dark teal
            "800": "17 94 89",  # Very dark teal
            "900": "19 78 74",  # Darkest teal
            "950": "4 47 46",  # Almost black teal
        },
        "secondary": {
            "50": "255 251 235",  # Very light beige
            "100": "254 243 199",  # Light beige
            "200": "253 230 138",  # Medium light beige
            "300": "252 211 77",  # Medium beige
            "400": "251 191 36",  # Beige
            "500": "245 158 11",  # Primary beige (matches frontend highlights)
            "600": "217 119 6",  # Darker beige
            "700": "180 83 9",  # Dark beige
            "800": "146 64 14",  # Very dark beige
            "900": "120 53 15",  # Darkest beige
            "950": "69 26 3",  # Almost black beige
        },
    },
    # "SITE_ICON": {
    #     "light": lambda request: static("dashboard/images/icon.svg"),  # light mode
    #     "dark": lambda request: static("dashboard/images/icon.svg"),  # dark mode
    # },
    # # "SITE_LOGO": lambda request: static("dashboard/images/logo.svg"),  # both modes, optimise for 32px height
    # "SITE_LOGO": {
    #     "light": lambda request: static("dashboard/images/logo.svg"),  # light mode
    #     "dark": lambda request: static("dashboard/images/icon.svg"),  # dark mode
    # },
    # "SITE_SYMBOL": "speed",  # symbol from icon set
    # "SITE_FAVICONS": [
    #     {
    #         "rel": "icon",
    #         "sizes": "32x32",
    #         "type": "image/ico+xml",
    #         "href": lambda request: static("favicon.ico"),
    #     },
    # ],
    "TABS": [
        {
            "models": ["messaging.group", "messaging.groupuser"],
            "items": [
                {
                    "title": _("گروهها"),
                    "icon": "groups",
                    "link": reverse_lazy("admin:messaging_group_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("کاربران گروه"),
                    "icon": "group_add",
                    "link": reverse_lazy("admin:messaging_groupuser_changelist"),
                    "permission": is_superuser_only,
                },
            ],
        },
        {
            "models": ["base.comment", "base.commentreply", "base.userreview"],
            "items": [
                {
                    "title": _("نظرات"),
                    "icon": "comment",
                    "link": reverse_lazy("admin:base_comment_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("پاسخ نظرات"),
                    "icon": "reply",
                    "link": reverse_lazy("admin:base_commentreply_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("نظرات کاربران"),
                    "icon": "emoji_events",
                    "link": reverse_lazy("admin:base_userreview_changelist"),
                    "permission": is_superuser_only,
                },
            ],
        },
        {
            "models": [
                "community.gratitudepost",
                "community.gratitudereaction",
                "community.gratituderepost",
                "community.gratitudereply",
                "community.event",
                "community.eventticket",
                "community.donation",
                "community.donationcampaign",
            ],
            "items": [
                {
                    "title": _("دیوار شکرگزاری"),
                    "icon": "volunteer_activism",
                    "link": reverse_lazy("admin:community_gratitudepost_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("واکنشهای شکرگزاری"),
                    "icon": "thumb_up",
                    "link": reverse_lazy("admin:community_gratitudereaction_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("بازپخشهای شکرگزاری"),
                    "icon": "repeat",
                    "link": reverse_lazy("admin:community_gratituderepost_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("پاسخهای شکرگزاری"),
                    "icon": "reply",
                    "link": reverse_lazy("admin:community_gratitudereply_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("رویدادها"),
                    "icon": "event",
                    "link": reverse_lazy("admin:community_event_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("بلیط رویدادها"),
                    "icon": "confirmation_number",
                    "link": reverse_lazy("admin:community_eventticket_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("حمایتهای مالی"),
                    "icon": "savings",
                    "link": reverse_lazy("admin:community_donation_changelist"),
                    "permission": is_superuser_only,
                },
                {
                    "title": _("کمپینهای حمایت مالی"),
                    "icon": "campaign",
                    "link": reverse_lazy("admin:community_donationcampaign_changelist"),
                    "permission": is_superuser_only,
                },
            ],
        },
    ],
    "SIDEBAR": {
        "show_search": False,  # Search in applications and models names
        "show_all_applications": False,  # Dropdown with all applications and models
        "navigation": [
            {
                "title": _("ناوبری"),
                "separator": False,  # Top border
                "collapsible": True,
                "items": [
                    {
                        "title": _("داشبورد"),
                        "icon": "dashboard",  # Supported icon set: https://fonts.google.com/icons
                        "link": reverse_lazy("admin:index"),
                        # "badge": "sample_app.badge_callback",
                        "permission": has_any_group_access,
                    },
                ],
            },
            {
                "title": _("مدیریت حسابها"),
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": _("کاربران ادمین"),
                        "icon": "admin_panel_settings",
                        "link": reverse_lazy("admin:account_adminuserproxy_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("کاربران استاد"),
                        "icon": "school",
                        "link": reverse_lazy(
                            "admin:account_teacheruserproxy_changelist"
                        ),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("کاربران نویسنده"),
                        "icon": "edit_note",
                        "link": reverse_lazy(
                            "admin:account_writeruserproxy_changelist"
                        ),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("کاربران"),
                        "icon": "group",
                        "link": reverse_lazy(
                            "admin:account_normaluserproxy_changelist"
                        ),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("کاربران مشتری"),
                        "icon": "shopping_cart",
                        "link": reverse_lazy(
                            "admin:account_customeruserproxy_changelist"
                        ),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("کاربران جدید"),
                        "icon": "person_add",
                        "link": reverse_lazy("admin:account_newuserproxy_changelist"),
                        "badge": "apps.account.utils.new_user_badge_callback",
                        "permission": is_superuser_only,
                    },
                ],
            },
            {
                "title": _("مدیریت دورهها"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("دستهبندیها"),
                        "icon": "folder",
                        "link": reverse_lazy("admin:courses_category_changelist"),
                        "permission": is_superuser_or_teacher,
                    },
                    {
                        "title": _("دورهها"),
                        "icon": "school",
                        "link": reverse_lazy("admin:courses_course_changelist"),
                        "permission": is_superuser_or_teacher,
                    },
                    {
                        "title": _("مسیرهای یادگیری"),
                        "icon": "route",
                        "link": reverse_lazy("admin:courses_learningpath_changelist"),
                        "permission": is_superuser_only,
                    },
                    # {
                    #     "title": _("فصلها"),
                    #     "icon": "book",
                    #     "link": reverse_lazy("admin:courses_chapter_changelist"),
                    #     "permission": is_superuser_or_teacher,
                    # },
                    # {
                    #     "title": _("قسمتها"),
                    #     "icon": "video_library",
                    #     "link": reverse_lazy("admin:courses_episode_changelist"),
                    #     "permission": is_superuser_or_teacher,
                    # },
                    # {
                    #     "title": _("مسیرهای دوره"),
                    #     "icon": "track_changes",
                    #     "link": reverse_lazy("admin:courses_coursetrack_changelist"),
                    # },
                    # {
                    #     "title": _("مسیرهای قسمت"),
                    #     "icon": "track_changes",
                    #     "link": reverse_lazy("admin:courses_episodetrack_changelist"),
                    # },
                ],
            },
            {
                "title": _("مدیریت بلاگ"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("دستهبندیها"),
                        "icon": "folder_open",
                        "link": reverse_lazy("admin:blog_category_changelist"),
                        "permission": is_superuser_or_writer,
                    },
                    {
                        "title": _("تگها"),
                        "icon": "label",
                        "link": reverse_lazy("admin:blog_tag_changelist"),
                        "permission": is_superuser_or_writer,
                    },
                    {
                        "title": _("پستها"),
                        "icon": "article",
                        "link": reverse_lazy("admin:blog_post_changelist"),
                        "permission": is_superuser_or_writer,
                    },
                ],
            },
            {
                "title": _("مدیریت انجمن"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("مدیریت دیوار شکرگذاری"),
                        "icon": "volunteer_activism",
                        "link": reverse_lazy("admin:community_gratitudepost_changelist"),
                        "badge": "apps.community.utils.pending_gratitude_badge_callback",
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("واکنشهای شکرگزاری"),
                        "icon": "thumb_up",
                        "link": reverse_lazy("admin:community_gratitudereaction_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("بازپخشهای شکرگزاری"),
                        "icon": "repeat",
                        "link": reverse_lazy("admin:community_gratituderepost_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("پاسخهای شکرگزاری"),
                        "icon": "reply",
                        "link": reverse_lazy("admin:community_gratitudereply_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("رویدادها و همایش‌ها"),
                        "icon": "event",
                        "link": reverse_lazy("admin:community_event_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("بلیط رویدادها"),
                        "icon": "check_circle",
                        "link": reverse_lazy("admin:community_eventticket_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("کمپینهای حمایت مالی"),
                        "icon": "campaign",
                        "link": reverse_lazy("admin:community_donationcampaign_changelist"),
                        "permission": is_superuser_only,
                    },
                ],
            },
            {
                "title": _("مدیریت فروشگاه"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("دستهبندیها"),
                        "icon": "category",
                        "link": reverse_lazy("admin:shop_category_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("محصولات"),
                        "icon": "inventory",
                        "link": reverse_lazy("admin:shop_product_changelist"),
                        "permission": is_superuser_only,
                    },
                ],
            },
            {
                "title": _("مدیریت سفارشات"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("تخفیفها"),
                        "icon": "local_offer",
                        "link": reverse_lazy("admin:order_discount_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("سبدها"),
                        "icon": "shopping_basket",
                        "link": reverse_lazy("admin:order_basket_changelist"),
                        "permission": is_superuser_only,
                    },
                    # {
                    #     "title": _("اقلام سبد"),
                    #     "icon": "shopping_bag",
                    #     "link": reverse_lazy("admin:order_basketitem_changelist"),
                    #     "permission": is_superuser_only,
                    # },
                    {
                        "title": _("سفارشات"),
                        "icon": "receipt_long",
                        "link": reverse_lazy("admin:order_order_changelist"),
                        "permission": is_superuser_only,
                    },
                    # {
                    #     "title": _("اقلام سفارش"),
                    #     "icon": "list_alt",
                    #     "link": reverse_lazy("admin:order_orderitem_changelist"),
                    #     "permission": is_superuser_only,
                    # },
                ],
            },
            {
                "title": _("مدیریت پرداخت"),
                "separator": False,
                "collapsible": True,
                "items": [
                    # {
                    #     "title": _("کیف پولها"),
                    #     "icon": "account_balance_wallet",
                    #     "link": reverse_lazy("admin:payment_wallet_changelist"),
                    #     "permission": is_superuser_only,
                    # },
                    {
                        "title": _("دروازهها"),
                        "icon": "payment",
                        "link": reverse_lazy("admin:payment_gateway_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("تراکنشها"),
                        "icon": "account_balance",
                        "link": reverse_lazy("admin:payment_transaction_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("درخواستهای پرداخت سفارش"),
                        "icon": "request_quote",
                        "link": reverse_lazy(
                            "admin:payment_orderpaymentrequest_changelist"
                        ),
                        "permission": is_superuser_only,
                    },
                ],
            },
            {
                "title": _("مدیریت انجمن"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("مدیریت دیوار شکرگذاری"),
                        "icon": "volunteer_activism",
                        "link": reverse_lazy("admin:community_gratitudepost_changelist"),
                        "permission": is_superuser_only,
                    },
                ],
            },
            # {
            #     "title": _("پیامرسانی"),
            #     "separator": False,
            #     "collapsible": True,
            #     "items": [
            #         {
            #             "title": _("گروهها"),
            #             "icon": "groups",
            #             "link": reverse_lazy("admin:messaging_group_changelist"),
            #             "permission": is_superuser_only,
            #         },
            #         {
            #             "title": _("پیامهای گروه"),
            #             "icon": "cell_tower",
            #             "link": reverse_lazy("admin:messaging_groupmessage_changelist"),
            #             "permission": is_superuser_only,
            #         },
            #         {
            #             "title": _("پیامهای کاربران"),
            #             "icon": "sms",
            #             "link": reverse_lazy("admin:messaging_usermessage_changelist"),
            #             "permission": is_superuser_only,
            #         },
            #     ],
            # },
            {
                "title": _("مدیریت تماسها"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("تماس با ما"),
                        "icon": "contact_support",
                        "link": reverse_lazy("admin:base_contactus_changelist"),
                        "permission": is_superuser_only,
                    },
                ],
            },
            {
                "title": _("مدیریت پایه"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("استانها"),
                        "icon": "location_city",
                        "link": reverse_lazy("admin:base_province_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("شهرها"),
                        "icon": "location_on",
                        "link": reverse_lazy("admin:base_city_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("حمل و نقل"),
                        "icon": "local_shipping",
                        "link": reverse_lazy("admin:base_shipping_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("سوالات متداول"),
                        "icon": "help",
                        "link": reverse_lazy("admin:base_faq_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("نظرات کاربران"),
                        "icon": "emoji_events",
                        "link": reverse_lazy("admin:base_userreview_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("نظرات"),
                        "icon": "comment",
                        "link": reverse_lazy("admin:base_comment_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("پاسخ نظرات"),
                        "icon": "reply",
                        "link": reverse_lazy("admin:base_commentreply_changelist"),
                        "permission": is_superuser_only,
                    },
                ],
            },
            {
                "title": _("مدیریت صفحات"),
                "separator": False,
                "collapsible": True,
                "items": [
                    {
                        "title": _("صفحه اصلی"),
                        "icon": "home",
                        "link": reverse_lazy("admin:landing_landing_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("درباره ما"),
                        "icon": "info",
                        "link": reverse_lazy("admin:landing_aboutus_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("صفحه نظرات کاربران"),
                        "icon": "emoji_events",
                        "link": reverse_lazy("admin:landing_userreviewpage_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("اسلایدر"),
                        "icon": "view_carousel",
                        "link": reverse_lazy("admin:landing_slider_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("نوشته‌های رادیو"),
                        "icon": "radio",
                        "link": reverse_lazy("admin:landing_radiopost_changelist"),
                        "permission": is_superuser_only,
                    },
                    {
                        "title": _("بنرها"),
                        "icon": "campaign",
                        "link": reverse_lazy("admin:base_banner_changelist"),
                        "permission": is_superuser_only,
                    },
                ],
            },
        ],
    },
    "STYLES": [lambda request: static("dashboard/css/admin-panel-overrides.css")],
    "SCRIPTS": [],
}
