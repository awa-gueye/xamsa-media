# -*- coding: utf-8 -*-
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from .models import Profil


class InscriptionForm(forms.Form):
    type_profil = forms.ChoiceField(choices=Profil.TYPES)
    prenom = forms.CharField(max_length=60)
    nom = forms.CharField(max_length=60)
    email = forms.EmailField()
    telephone = forms.CharField(max_length=30, required=False)
    localisation = forms.CharField(max_length=120, required=False)
    organisation = forms.CharField(max_length=160, required=False)
    photo = forms.ImageField(required=False)
    mot_de_passe = forms.CharField(widget=forms.PasswordInput)
    confirmation = forms.CharField(widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
            raise forms.ValidationError('Un compte existe déjà avec cet email.')
        return email

    def clean(self):
        c = super().clean()
        mp, cf = c.get('mot_de_passe'), c.get('confirmation')
        if mp and cf and mp != cf:
            self.add_error('confirmation', 'Les mots de passe ne correspondent pas.')
        if mp:
            try:
                validate_password(mp)
            except forms.ValidationError as e:
                self.add_error('mot_de_passe', e)
        return c

    def save(self):
        d = self.cleaned_data
        user = User.objects.create_user(
            username=d['email'], email=d['email'],
            first_name=d['prenom'], last_name=d['nom'], password=d['mot_de_passe'])
        Profil.objects.create(
            user=user, type_profil=d['type_profil'], telephone=d.get('telephone', ''),
            localisation=d.get('localisation', ''), organisation=d.get('organisation', ''),
            photo=d.get('photo') or None)
        return user


class ConnexionForm(forms.Form):
    email = forms.EmailField()
    mot_de_passe = forms.CharField(widget=forms.PasswordInput)


from .models import Contribution


class ProfilForm(forms.ModelForm):
    """Modification par l'utilisateur de ses informations et de sa photo."""
    prenom = forms.CharField(max_length=60, required=False, label='Prénom')
    nom = forms.CharField(max_length=60, required=False, label='Nom')

    class Meta:
        model = Profil
        fields = ['type_profil', 'telephone', 'localisation', 'organisation', 'bio', 'photo']
        widgets = {
            'telephone': forms.TextInput(attrs={'placeholder': '+221 77 000 00 00'}),
            'localisation': forms.TextInput(attrs={'placeholder': 'Dakar, Sénégal'}),
            'organisation': forms.TextInput(attrs={'placeholder': 'Rédaction, association, université...'}),
            'bio': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Quelques mots sur vous (visibles sur votre profil public).'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user_id:
            self.fields['prenom'].initial = self.instance.user.first_name
            self.fields['nom'].initial = self.instance.user.last_name
        for f in self.fields.values():
            if not isinstance(f.widget, forms.ClearableFileInput):
                f.widget.attrs.setdefault('class', 'inp')

    def save(self, commit=True):
        profil = super().save(commit=False)
        user = profil.user
        user.first_name = self.cleaned_data.get('prenom', '')
        user.last_name = self.cleaned_data.get('nom', '')
        if commit:
            user.save()
            profil.save()
        return profil


class ContributionForm(forms.ModelForm):
    class Meta:
        model = Contribution
        fields = ['type', 'type_autre', 'destination', 'titre', 'categorie', 'resume',
                  'corps', 'image', 'video_url', 'fichier']
        widgets = {
            'titre': forms.TextInput(attrs={'placeholder': 'Un titre clair et accrocheur'}),
            'resume': forms.Textarea(attrs={
                'rows': 2, 'maxlength': 200,
                'placeholder': "Une ou deux phrases (200 caracteres maximum)."}),
            'corps': forms.Textarea(attrs={'rows': 12}),
            'video_url': forms.URLInput(attrs={'placeholder': 'https://www.youtube.com/watch?v=...'}),
            'type_autre': forms.TextInput(attrs={
                'placeholder': 'Precisez le type de contenu',
                'data-type-autre': '1'}),
        }
        labels = {
            'destination': 'Où publier cette contribution ?',
            'type_autre': 'Precisez',
        }
        help_texts = {
            'destination': "La rédaction validera avant publication dans la rubrique choisie.",
            'video_url': "Optionnel : lien YouTube. La vidéo sera affichée dans la publication.",
            'resume': "200 caracteres maximum.",
        }

    def __init__(self, types_autorises=None, est_admin=False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._est_admin = bool(est_admin)
        if types_autorises:
            self.fields['type'].choices = [(v, l) for v, l in Contribution.TYPES if v in types_autorises]
        # Liste deroulante des categories disponibles (alimentee par seed + admin).
        # On garde le champ CharField du modele : on stocke juste le nom choisi.
        from redaction.models import Categorie
        cats = list(Categorie.objects.values_list('nom', flat=True).order_by('nom'))
        choix = [('', '— Choisir une rubrique —')] + [(n, n) for n in cats]
        self.fields['categorie'] = forms.ChoiceField(
            choices=choix, required=False, label='Catégorie',
            widget=forms.Select(attrs={'class': 'inp'}))
        # Destinations reservees a l'administration : A la une, Mur de la presse.
        # Les utilisateurs externes ne doivent pas pouvoir les choisir.
        if not self._est_admin:
            self.fields['destination'].choices = [
                (v, l) for v, l in Contribution.DESTINATIONS
                if v not in Contribution.DESTINATIONS_ADMIN]
        self.fields['type_autre'].required = False
        for f in self.fields.values():
            if not isinstance(f.widget, forms.ClearableFileInput):
                f.widget.attrs.setdefault('class', 'inp')
        # L'editeur enrichi ecrit dans ce champ ; on l'identifie pour le JS.
        self.fields['corps'].widget.attrs['class'] = 'inp rich-source'

    def clean(self):
        cleaned = super().clean()
        # Quand 'Autre' est choisi, la precision est obligatoire.
        if cleaned.get('type') == 'autre' and not (cleaned.get('type_autre') or '').strip():
            self.add_error('type_autre',
                           "Merci de preciser le type de contenu quand vous choisissez 'Autre'.")
        # Securite : un utilisateur non admin ne peut pas forcer une destination admin
        # en trafiquant le HTML.
        if not self._est_admin and cleaned.get('destination') in Contribution.DESTINATIONS_ADMIN:
            self.add_error('destination',
                           "Cette destination est reservee a la redaction.")
        return cleaned

    def clean_resume(self):
        texte = (self.cleaned_data.get('resume') or '').strip()
        if len(texte) > 200:
            texte = texte[:200]
        return texte

    def clean_corps(self):
        """Assainit le HTML de l'editeur enrichi (anti-XSS) avant enregistrement."""
        from .sanitize import nettoyer_html
        return nettoyer_html(self.cleaned_data.get('corps', ''))

    def clean_image(self):
        from core.validators import valider_image
        return valider_image(self.cleaned_data.get('image'))

    def clean_fichier(self):
        from core.validators import valider_fichier
        return valider_fichier(self.cleaned_data.get('fichier'))
