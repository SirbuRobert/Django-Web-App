from django.test import TestCase
from django.urls import reverse

from .models import CustomUser


class OfertaPermissionTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(username='ion', password='parola-test-123')
        self.url = reverse('add_oferta_permission')

    def test_get_nu_acorda_permisiunea(self):
        # Given
        self.client.force_login(self.user)
        # When
        response = self.client.get(self.url)
        # Then
        self.assertEqual(response.status_code, 405)
        self.assertFalse(CustomUser.objects.get(pk=self.user.pk).has_perm('magazin.vizualizeaza_oferta'))

    def test_anonim_este_redirectionat_la_login(self):
        # When
        response = self.client.post(self.url)
        # Then
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}", fetch_redirect_response=False)

    def test_post_fara_oferta_afisata_este_refuzat(self):
        # Given
        self.client.force_login(self.user)
        # When
        response = self.client.post(self.url)
        # Then
        self.assertEqual(response.status_code, 403)
        self.assertFalse(CustomUser.objects.get(pk=self.user.pk).has_perm('magazin.vizualizeaza_oferta'))

    def test_post_dupa_oferta_afisata_acorda_permisiunea(self):
        # Given
        self.client.force_login(self.user)
        session = self.client.session
        session['oferta_disponibila'] = True
        session.save()
        # When
        response = self.client.post(self.url)
        # Then
        self.assertRedirects(response, reverse('oferta'))
        self.assertTrue(CustomUser.objects.get(pk=self.user.pk).has_perm('magazin.vizualizeaza_oferta'))


class RegisterFormTests(TestCase):
    def date_valide(self, **extra):
        data = {
            'username': 'maria',
            'email': 'maria@example.com',
            'password1': 'Parola-Sigura-2024',
            'password2': 'Parola-Sigura-2024',
        }
        data.update(extra)
        return data

    def test_inregistrare_fara_telefon_si_adresa(self):
        # When
        response = self.client.post(reverse('register'), self.date_valide())
        # Then
        self.assertRedirects(response, reverse('login'))
        self.assertTrue(CustomUser.objects.filter(username='maria').exists())

    def test_telefon_invalid_da_eroare_in_formular(self):
        # When
        response = self.client.post(reverse('register'), self.date_valide(phone_number='07ab'))
        # Then
        self.assertEqual(response.status_code, 200)
        self.assertIn('phone_number', response.context['form'].errors)

    def test_adresa_prea_scurta_da_eroare_in_formular(self):
        # When
        response = self.client.post(reverse('register'), self.date_valide(address='Str. 1'))
        # Then
        self.assertEqual(response.status_code, 200)
        self.assertIn('address', response.context['form'].errors)
