
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hms.settings')
django.setup()

from pathlib import Path
from django.conf import settings
from django.core.files.base import ContentFile
from home.models import doctor

success = 0
failed = []

for d in doctor.objects.all():

    image_name = d.doctor_image.name

    if not image_name:
        continue

    # Skip the first image already uploaded
    if image_name == 'media/doctor/doctor_bugbig':
        continue

    local_path = settings.BASE_DIR / 'media' / image_name

    if not local_path.exists():
        failed.append((d.doctor_name, 'Local image not found'))
        continue

    try:
        with local_path.open('rb') as image_file:
            saved_name = d.doctor_image.storage.save(
                image_name,
                ContentFile(image_file.read())
            )

        d.doctor_image.name = saved_name
        d.save(update_fields=['doctor_image'])

        success += 1
        print('Uploaded:', d.doctor_name)

    except Exception as e:
        failed.append((d.doctor_name, str(e)))

print('\nUpload completed!')
print('Successfully uploaded:', success)
print('Failed:', failed)
