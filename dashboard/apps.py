from django.apps import AppConfig
from django.apps import AppConfig
import threading

#This class is used to start the background thread for periodic report generation when the app is ready. It ensures that the generate_periodic_summary function runs in a separate thread, allowing it to execute independently of the main application flow without blocking it.

class DashboardConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dashboard'

    def ready(self):
        from .report_generator import generate_periodic_summary
        thread = threading.Thread(target=generate_periodic_summary, daemon=True)
        thread.start()