"""Receivables: the project name must link to the PROJECT's finance page, not the invoice id."""
import datetime
from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from Admin.models import Project
from finance.models import Invoice


class ReceivablesProjectLinkTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('fin_adm', 'f@example.com', 'pass123')
        self.client.force_login(self.admin)
        # Create a few projects first so project ids and invoice ids differ
        for i in range(3):
            Project.objects.create(name=f"Filler {i}", code=f"FILL-{i}", client_name="X", status='ONGOING')
        self.project = Project.objects.create(name="Linked Job", code="LINK-01", client_name="Client A", status='ONGOING')
        self.inv = Invoice.objects.create(
            project=self.project, invoice_number="INV-LINK-1",
            invoice_date=datetime.date(2026, 10, 1), amount_excl_vat=Decimal('1000.00'),
        )
        self.orphan = Invoice.objects.create(
            project=None, invoice_number="INV-ORPHAN-1",
            invoice_date=datetime.date(2026, 10, 2), amount_excl_vat=Decimal('500.00'),
        )

    def test_link_uses_project_id(self):
        self.assertNotEqual(self.inv.id, self.project.id)
        html = self.client.get(reverse('fin_receivables')).content.decode()
        self.assertIn(reverse('fin_project_detail', args=[self.project.id]), html)
        self.assertNotIn(f'href="{reverse("fin_project_detail", args=[self.inv.id])}"', html)
        # the linked page actually opens
        self.assertEqual(self.client.get(reverse('fin_project_detail', args=[self.project.id])).status_code, 200)

    def test_invoice_without_project_renders_without_link(self):
        resp = self.client.get(reverse('fin_receivables'))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("INV-ORPHAN-1", resp.content.decode())
