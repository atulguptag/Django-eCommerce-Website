from django.conf import settings
from django.templatetags.static import static


def storefront(request):
    number = ''.join(char for char in settings.STORE_WHATSAPP_NUMBER if char.isdigit())
    phone_number = settings.STORE_CONTACT_NUMBER
    phone_digits = ''.join(char for char in phone_number if char.isdigit())
    logo_path = settings.STORE_LOGO_STATIC_PATH

    return {
        'storefront': {
            'name': settings.STORE_NAME,
            'preview': settings.DEBUG and settings.STORE_PREVIEW,
            'logo_url': static(logo_path) if logo_path else '',
            'whatsapp_url': f'https://wa.me/{number}' if number else '',
            'instagram_url': settings.STORE_INSTAGRAM_URL,
            'location': settings.STORE_LOCATION,
            'city': settings.STORE_CITY,
            'phone_number': phone_number,
            'phone_url': f'tel:{phone_digits}' if phone_digits else '',
            'map_url': settings.STORE_MAP_URL,
        }
    }
