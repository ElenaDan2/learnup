from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('mainapp', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Highlight',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text_selectat', models.TextField()),
                ('context_inainte', models.CharField(blank=True, default='', max_length=60)),
                ('context_dupa', models.CharField(blank=True, default='', max_length=60)),
                ('culoare', models.CharField(choices=[('galben', 'Galben'), ('verde', 'Verde'), ('roz', 'Roz'), ('albastru', 'Albastru')], default='galben', max_length=10)),
                ('creat_la', models.DateTimeField(auto_now_add=True)),
                ('lectie', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='highlights', to='mainapp.lectie')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='highlights', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Notita',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.TextField()),
                ('creat_la', models.DateTimeField(auto_now_add=True)),
                ('modificat_la', models.DateTimeField(auto_now=True)),
                ('highlight', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='notite', to='mainapp.highlight')),
                ('lectie', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notite', to='mainapp.lectie')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notite', to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]