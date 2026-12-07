from django.template.loaders.app_directories import Loader as AppDirsLoader
from django.core.exceptions import SuspiciousFileOperation
from django.utils._os import safe_join
from django.template import Origin

class CustomAppDirsLoader(AppDirsLoader):
    def get_template_sources(self, template_name):
        app_target = None
        cleaned_name = template_name
        
        if template_name.startswith('lifelink/'):
            app_target = 'userapp'
            cleaned_name = template_name[len('lifelink/'):]
        elif template_name.startswith('adminapp/'):
            app_target = 'adminapp'
            cleaned_name = template_name[len('adminapp/'):]
        elif template_name.startswith('adminpanel/'):
            app_target = 'adminapp'
            cleaned_name = template_name[len('adminpanel/'):]
        elif template_name.startswith('donorapp/'):
            app_target = 'donorapp'
            cleaned_name = template_name[len('donorapp/'):]
        elif template_name.startswith('patientapp/'):
            app_target = 'patientapp'
            cleaned_name = template_name[len('patientapp/'):]
            
        if app_target:
            # Route specifically to the target app's templates folder
            for template_dir in self.get_dirs():
                dir_path = str(template_dir).replace('\\', '/')
                if dir_path.endswith(f'/{app_target}/templates'):
                    try:
                        name = safe_join(template_dir, cleaned_name)
                    except SuspiciousFileOperation:
                        continue
                    yield Origin(
                        name=name,
                        template_name=template_name,
                        loader=self,
                    )
                    return
                    
        # Fallback search behavior
        for template_dir in self.get_dirs():
            try:
                name = safe_join(template_dir, cleaned_name)
            except SuspiciousFileOperation:
                continue
            yield Origin(
                name=name,
                template_name=cleaned_name,
                loader=self,
            )
