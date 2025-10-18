# -*- coding: utf-8 -*-
"""
Email Validator Modülü
Email adreslerini doğrular ve filtreler
"""

import re
import dns.resolver
import validators
from typing import Tuple
import config


class EmailValidator:
    """Email doğrulama ve filtreleme sınıfı"""
    
    def __init__(self):
        self.invalid_patterns = [re.compile(pattern) for pattern in config.INVALID_PATTERNS]
        self.temp_domains = set(config.TEMP_EMAIL_DOMAINS)
    
    def validate(self, email: str) -> Tuple[bool, str]:
        """
        Email adresini doğrular
        
        Args:
            email: Doğrulanacak email adresi
        
        Returns:
            (geçerli_mi: bool, hata_mesajı: str)
        """
        email = email.lower().strip()
        
        # Temel format kontrolü
        if not validators.email(email):
            return False, "Geçersiz email formatı"
        
        # @ işareti kontrolü
        if '@' not in email:
            return False, "@ işareti eksik"
        
        local, domain = email.split('@', 1)
        
        # Local part kontrolü
        if not local or len(local) > 64:
            return False, "Geçersiz local part"
        
        # Domain kontrolü
        if not domain or len(domain) > 255:
            return False, "Geçersiz domain"
        
        # Geçici email kontrolü
        if config.BLOCK_TEMP_EMAILS and self._is_temp_email(domain):
            return False, "Geçici email servisi"
        
        # Geçersiz pattern kontrolü
        if self._matches_invalid_pattern(email):
            return False, "Geçersiz email pattern'i"
        
        # MX kaydı kontrolü (opsiyonel, yavaş olabilir)
        if config.VERIFY_MX_RECORDS:
            if not self._has_mx_record(domain):
                return False, "MX kaydı bulunamadı"
        
        return True, "Geçerli"
    
    def _is_temp_email(self, domain: str) -> bool:
        """
        Domain'in geçici email servisi olup olmadığını kontrol eder
        """
        return domain.lower() in self.temp_domains
    
    def _matches_invalid_pattern(self, email: str) -> bool:
        """
        Email'in geçersiz pattern'lerden birine uyup uymadığını kontrol eder
        """
        for pattern in self.invalid_patterns:
            if pattern.match(email):
                return True
        return False
    
    def _has_mx_record(self, domain: str) -> bool:
        """
        Domain'in MX (Mail Exchange) kaydı olup olmadığını kontrol eder
        
        Bu, email'in gerçekten teslim edilebilir olup olmadığını anlamak için kullanılır
        """
        try:
            # MX kayıtlarını sorgula
            mx_records = dns.resolver.resolve(domain, 'MX')
            return len(mx_records) > 0
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.Timeout, Exception):
            # MX kaydı yoksa veya hata oluşursa
            try:
                # A kaydı kontrol et (bazı domainler direkt A kaydı kullanır)
                a_records = dns.resolver.resolve(domain, 'A')
                return len(a_records) > 0
            except:
                return False
    
    def get_domain(self, email: str) -> str:
        """Email adresinden domain'i çıkarır"""
        if '@' in email:
            return email.split('@')[1].lower()
        return ""
    
    def is_corporate_email(self, email: str) -> bool:
        """
        Email'in kurumsal bir email olup olmadığını tahmin eder
        (gmail, hotmail, yahoo gibi genel servisler hariç)
        """
        domain = self.get_domain(email)
        
        # Yaygın kişisel email sağlayıcıları
        personal_providers = [
            'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
            'live.com', 'aol.com', 'icloud.com', 'mail.com',
            'yandex.com', 'protonmail.com', 'gmx.com', 'zoho.com',
            'yandex.ru', 'mail.ru', 'rambler.ru'
        ]
        
        return domain not in personal_providers


# Test fonksiyonu
if __name__ == "__main__":
    validator = EmailValidator()
    
    test_emails = [
        "info@example.com",
        "support@cybersecurity.com",
        "test@tempmail.com",
        "invalid-email",
        "noreply@newsletter.com",
        "admin@valid-company.com"
    ]
    
    print("Email Doğrulama Testleri:\n")
    for email in test_emails:
        is_valid, message = validator.validate(email)
        status = "✓ GEÇERLİ" if is_valid else "✗ GEÇERSİZ"
        print(f"{status}: {email} - {message}")
        
        if is_valid:
            is_corporate = validator.is_corporate_email(email)
            print(f"  → Kurumsal: {'Evet' if is_corporate else 'Hayır'}")

