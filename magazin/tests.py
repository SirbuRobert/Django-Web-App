import json
import tempfile
from datetime import date, timedelta
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Album, Artist, CustomUser, Stoc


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


class ContactFormTests(TestCase):
    def date_valide(self, **extra):
        data = {
            'nume': 'Ion',
            'email': 'ion@example.com',
            'confirmare_email': 'ion@example.com',
            'tip_mesaj': 'intrebare',
            'subiect': 'Intrebare',
            'minim_zile_asteptare': 2,
            'mesaj': 'Aveti albumul acesta in stoc Ion',
        }
        data.update(extra)
        return data

    def test_mesaj_gol_da_eroare_in_formular(self):
        # When
        response = self.client.post(reverse('contact'), self.date_valide(mesaj=''))
        # Then
        self.assertEqual(response.status_code, 200)
        self.assertIn('mesaj', response.context['form'].errors)

    def test_nume_prea_lung_da_eroare_in_formular(self):
        # When
        response = self.client.post(reverse('contact'), self.date_valide(nume='Constantinescu'))
        # Then
        self.assertEqual(response.status_code, 200)
        self.assertIn('nume', response.context['form'].errors)


class ContactVarstaTests(TestCase):
    def test_varsta_cu_o_zi_inainte_de_aniversare(self):
        # Given
        azi = date.today()
        nastere = azi.replace(year=azi.year - 20) + timedelta(days=1)
        data = {
            'nume': 'Ion',
            'data_nasterii': nastere.isoformat(),
            'email': 'ion@example.com',
            'confirmare_email': 'ion@example.com',
            'tip_mesaj': 'intrebare',
            'subiect': 'Intrebare',
            'minim_zile_asteptare': 2,
            'mesaj': 'Aveti albumul acesta in stoc Ion',
        }
        with tempfile.TemporaryDirectory() as tmp, override_settings(BASE_DIR=Path(tmp)):
            # When
            response = self.client.post(reverse('contact'), data)
            # Then
            self.assertRedirects(response, reverse('contact'))
            fisiere = list((Path(tmp) / 'magazin' / 'mesaje').glob('mesaj_*.json'))
            self.assertEqual(len(fisiere), 1)
            mesaj = json.loads(fisiere[0].read_text(encoding='utf-8'))
            self.assertEqual(mesaj['varsta'], '19 ani și 11 luni')


class AuthViewsTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(username='ion', password='parola-test-123')

    def test_profil_cere_autentificare(self):
        # When
        response = self.client.get(reverse('profile'))
        # Then
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('profile')}")

    def test_logout_prin_get_nu_este_permis(self):
        # Given
        self.client.force_login(self.user)
        # When
        response = self.client.get(reverse('logout'))
        # Then
        self.assertEqual(response.status_code, 405)

    def test_logout_prin_post(self):
        # Given
        self.client.force_login(self.user)
        # When
        response = self.client.post(reverse('logout'))
        # Then
        self.assertRedirects(response, reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)


class FiltreTests(TestCase):
    def test_filtre_invalide_pentru_albume_sunt_ignorate(self):
        # When
        response = self.client.get(reverse('album_list'), {'pret_min': 'abc', 'data_min': 'foo', 'artist': 'x'})
        # Then
        self.assertEqual(response.status_code, 200)

    def test_filtre_invalide_pentru_instrumente_sunt_ignorate(self):
        # When
        response = self.client.get(reverse('instrument_list'), {'pret_min': 'abc', 'pret_max': '1e'})
        # Then
        self.assertEqual(response.status_code, 200)


class CosApiTests(TestCase):
    def setUp(self):
        artist = Artist.objects.create(nume='Artist', biografie='-', tara='RO', an_formare=2000)
        self.album = Album.objects.create(
            titlu='Album', artist=artist, data_lansare=date(2020, 1, 1), pret=50, descriere='-'
        )
        Stoc.objects.create(produs_id=self.album.id, tip_produs='album', cantitate=3, locatie_depozit='A1')

    def post(self, url_name, body):
        return self.client.post(reverse(url_name), body, content_type='application/json')

    def test_body_invalid_returneaza_400(self):
        # When
        response = self.post('add_to_cart', 'nu e json')
        # Then
        self.assertEqual(response.status_code, 400)

    def test_cantitate_negativa_returneaza_400(self):
        # When
        response = self.post('add_to_cart', {'product_id': self.album.id, 'product_type': 'album', 'quantity': -5})
        # Then
        self.assertEqual(response.status_code, 400)

    def test_actualizare_cu_cantitate_invalida_returneaza_400(self):
        # When
        response = self.post('update_cart_quantity', {'product_id': self.album.id, 'product_type': 'album', 'quantity': 'abc'})
        # Then
        self.assertEqual(response.status_code, 400)

    def test_adaugare_valida(self):
        # When
        response = self.post('add_to_cart', {'product_id': self.album.id, 'product_type': 'album', 'quantity': 2})
        # Then
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertEqual(response.json()['stock_count'], 3)

    def test_stergerea_produsului_sterge_stocul(self):
        # When
        self.album.delete()
        # Then
        self.assertFalse(Stoc.objects.filter(tip_produs='album').exists())
