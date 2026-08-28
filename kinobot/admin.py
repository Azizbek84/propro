from django.contrib import admin

from .models import Kino, TelegramUser, YordamSorov, Reklama


@admin.register(Kino)
class KinoAdmin(admin.ModelAdmin):
    list_display = ('kod', 'nomi', 'janr', 'yil', 'til', 'created_at')
    search_fields = ('kod', 'nomi')
    list_filter = ('janr', 'yil', 'til')


@admin.register(TelegramUser)
class TelegramUserAdmin(admin.ModelAdmin):
    list_display = ('user_id', 'username', 'first_name', 'last_name', 'joined_at', 'last_active')
    search_fields = ('user_id', 'username', 'first_name', 'last_name')


@admin.register(YordamSorov)
class YordamSorovAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'javob_berildi', 'created_at')
    list_filter = ('javob_berildi',)
    search_fields = ('xabar',)


@admin.register(Reklama)
class ReklamaAdmin(admin.ModelAdmin):
    list_display = ('id', 'created_at')
