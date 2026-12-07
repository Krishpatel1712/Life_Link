from django.core.management.base import BaseCommand
from userapp.ml_model import train_and_save_ml_model, invalidate_cache


class Command(BaseCommand):
    help = "Trains and serializes the Random Forest + Survival ML Models."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE(
            "Training Random Forest Classifier (compatibility) and "
            "Logistic Regression (survival) models on synthetic dataset..."
        ))
        invalidate_cache()
        metadata = train_and_save_ml_model()
        self.stdout.write(self.style.SUCCESS(
            f"✅ Models trained & saved!\n"
            f"   RF Accuracy:        {metadata['accuracy_pct']}%\n"
            f"   RF Precision:       {metadata['precision_pct']}%\n"
            f"   RF Recall:          {metadata['recall_pct']}%\n"
            f"   RF F1 Score:        {metadata['f1_score_pct']}%\n"
            f"   RF ROC-AUC:         {metadata['roc_auc_pct']}%\n"
            f"   RF CV Accuracy:     {metadata['cv_mean_accuracy_pct']}% ± {metadata['cv_std_pct']}%\n"
            f"   Survival Accuracy:  {metadata['survival_accuracy_pct']}%\n"
            f"   Survival ROC-AUC:   {metadata['survival_roc_auc_pct']}%\n"
            f"   Dataset:            {metadata['data_type']}\n"
            f"   Samples:            {metadata['n_samples']}"
        ))
