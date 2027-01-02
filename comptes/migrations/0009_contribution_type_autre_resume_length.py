# Generated manually
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('comptes', '0008_contribution_destination_contribution_video_url'),
    ]

    operations = [
        migrations.AddField(
            model_name='contribution',
            name='type_autre',
            field=models.CharField(
                blank=True, help_text="Renseigne seulement quand type = 'autre'.",
                max_length=60, verbose_name='Type personnalise'),
        ),
        migrations.AlterField(
            model_name='contribution',
            name='resume',
            field=models.CharField(
                blank=True, help_text='200 caracteres maximum.', max_length=200,
                verbose_name='Résumé'),
        ),
        migrations.AlterField(
            model_name='contribution',
            name='type',
            field=models.CharField(
                choices=[
                    ('sujet', 'Proposition de sujet'),
                    ('article', 'Article'),
                    ('enquete', 'Enquête'),
                    ('rapport', 'Rapport / dossier'),
                    ('tribune', 'Tribune / analyse'),
                    ('cours', 'Cours / formation'),
                    ('audio', 'Audio'),
                    ('video', 'Vidéo'),
                    ('autre', 'Autre (à préciser)'),
                ],
                default='sujet', max_length=20),
        ),
        migrations.AlterField(
            model_name='contribution',
            name='destination',
            field=models.CharField(
                blank=True, choices=[
                    ('', 'Espace contribution (par défaut)'),
                    ('a_la_une', 'À la une (admin)'),
                    ('mur_presse', 'Mur de la presse (admin)'),
                    ('enquete', 'Enquêtes'),
                    ('reportage', 'Reportages'),
                    ('dossier', 'Dossiers'),
                    ('politique', 'Actualité · Politique'),
                    ('cours', 'Académie · Cours'),
                    ('formation', 'Académie · Formation'),
                    ('concours', 'Communauté · Concours'),
                    ('opportunite', 'Communauté · Opportunité'),
                    ('association', 'Communauté · Association de presse'),
                    ('histoire', 'Médias du Sénégal · Histoire des médias'),
                    ('portrait', 'Médias du Sénégal · Portrait de journaliste'),
                ],
                default='', max_length=20, verbose_name='Destination (rubrique)'),
        ),
    ]
