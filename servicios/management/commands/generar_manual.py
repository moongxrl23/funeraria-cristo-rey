"""Genera MANUAL_DE_VISTAS.md a partir de servicios/manual.py (la misma fuente de la página «Ayuda y manual»)."""
from django.conf import settings
from django.core.management.base import BaseCommand

from servicios import manual


class Command(BaseCommand):
    help = "Escribe MANUAL_DE_VISTAS.md en la raíz del proyecto."

    def handle(self, *args, **opts):
        destino = settings.BASE_DIR / "MANUAL_DE_VISTAS.md"
        destino.write_text(manual.markdown(), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Manual escrito en {destino}"))
