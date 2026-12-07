from .models import AdminNotification

def admin_notifications_processor(request):
    if request.user and request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        try:
            unread_count = AdminNotification.objects.filter(is_read=False).count()
            recent_notifications = AdminNotification.objects.all().order_by('-created_at')[:5]
            return {
                'unread_notifications_count': unread_count,
                'recent_notifications': recent_notifications
            }
        except Exception:
            pass
    return {
        'unread_notifications_count': 0,
        'recent_notifications': []
    }
