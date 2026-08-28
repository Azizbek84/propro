from django.db import models


class Kino(models.Model):
    kod = models.IntegerField(unique=True)
    nomi = models.CharField(max_length=255)
    janr = models.CharField(max_length=100, blank=True, null=True)
    yil = models.IntegerField(blank=True, null=True)
    davomiylik = models.CharField(max_length=50, blank=True, null=True)
    tavsif = models.TextField(blank=True, null=True)
    til = models.CharField(max_length=50, blank=True, null=True)
    rasm_url = models.CharField(max_length=200, blank=True, null=True)
    kino_url = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.kod} - {self.nomi}"


class TelegramUser(models.Model):
    user_id = models.BigIntegerField(unique=True)
    username = models.CharField(max_length=100, blank=True, null=True)
    first_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    last_active = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.username or str(self.user_id)


class YordamSorov(models.Model):
    user = models.ForeignKey(TelegramUser, on_delete=models.CASCADE)
    xabar = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    javob_berildi = models.BooleanField(default=False)

    def __str__(self):
        return f"So'rov #{self.id}"


class Reklama(models.Model):
    matn = models.TextField()
    rasm_url = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Reklama #{self.id}"
