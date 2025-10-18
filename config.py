# -*- coding: utf-8 -*-
"""
Konfigürasyon Ayarları
Mail Scraper Sistemi için tüm ayarlar
"""

import os
from pathlib import Path

# Proje Ayarları
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Dizinleri oluştur
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Veritabanı Ayarları
DATABASE_PATH = DATA_DIR / "emails.db"
EXPORT_CSV_PATH = DATA_DIR / "emails_export.csv"

# Scraping Ayarları
MAX_DEPTH = 3  # Maksimum tarama derinliği
MAX_PAGES_PER_DOMAIN = 50  # Domain başına maksimum sayfa sayısı
REQUEST_TIMEOUT = 10  # HTTP request timeout (saniye)
REQUEST_DELAY = 1  # İstekler arası bekleme süresi (saniye)
MAX_CONCURRENT_REQUESTS = 5  # Eşzamanlı request sayısı

# User Agent (Bot gibi görünmemek için)
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
]

# Email Validation Ayarları
VERIFY_MX_RECORDS = True  # MX kaydı kontrolü yap
BLOCK_TEMP_EMAILS = True  # Geçici email servislerini engelle

# Geçici email servisleri (engellenecek)
TEMP_EMAIL_DOMAINS = [
    'tempmail.com', 'mailinator.com', '10minutemail.com', 'guerrillamail.com',
    'throwaway.email', 'temp-mail.org', 'fake-mail.com', 'trashmail.com',
    'yopmail.com', 'getnada.com', 'maildrop.cc', 'mintemail.com'
]

# Geçersiz email desenleri
INVALID_PATTERNS = [
    r'.*@example\.com$',
    r'.*@test\.com$',
    r'.*@localhost$',
    r'^noreply@.*',
    r'^no-reply@.*',
    r'.*\.(png|jpg|jpeg|gif|css|js)$'
]

# Hedef Anahtar Kelimeler (sayfalarda aranacak)
TARGET_KEYWORDS = [
    'contact', 'about', 'team', 'staff', 'directory',
    'iletişim', 'hakkında', 'ekip', 'kadro', 'bize-ulaşın'
]

# Log Ayarları
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FILE = LOGS_DIR / "scraper.log"

# Export Ayarları
AUTO_EXPORT_CSV = True  # Otomatik CSV export
EXPORT_INTERVAL = 100  # Kaç emailde bir export yapılacak

