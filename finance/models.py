from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator

class Category(models.Model):
    class Kind(models.TextChoices):
        INCOME = "INCOME", "Доход"
        EXPENSE = "EXPENSE", "Расход"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="categories", verbose_name='Пользователь')
    name = models.CharField(max_length=120, verbose_name='Описание')
    kind = models.CharField(max_length=10, choices=Kind.choices, verbose_name='Доход/Расход')

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        unique_together = ("user", "name", "kind")
        ordering = ["kind", "name"]

    def __str__(self):
        return f"{self.get_kind_display()}: {self.name}"

class Transaction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="transactions", verbose_name="Пользователь")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="transactions", verbose_name='Категория')
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)], verbose_name='Сумма')
    date = models.DateField(verbose_name='Дата')
    note = models.CharField(max_length=255, blank=True, verbose_name='Примечание')

    class Meta:
        verbose_name = 'Операция'
        verbose_name_plural = 'Операции'
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.date} {self.amount} ({self.category})"
