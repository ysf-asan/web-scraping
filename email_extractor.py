# -*- coding: utf-8 -*-
"""
Email Extractor Modülü
Web sayfalarından email adresi çıkarır
"""

import re
from typing import List, Set
from urllib.parse import unquote


class EmailExtractor:
    """Email adresi çıkarma ve temizleme sınıfı"""
    
    # Email regex pattern'leri
    EMAIL_PATTERNS = [
        # Standart email formatı
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        # Mailto linklerindeki emailler
        r'mailto:([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,})',
        # Nokta ve tire ile ayrılmış emailler
        r'\b[A-Za-z0-9][A-Za-z0-9._-]*@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        # Alt çizgi içeren emailler
        r'\b[A-Za-z0-9._+-]+@[A-Za-z0-9_.-]+\.[A-Z|a-z]{2,}\b',
    ]
    
    # Gizlenmiş email pattern'leri (sıralı değiştirme için)
    OBFUSCATED_PATTERNS = [
        # @ yerine kullanılanlar
        (r'\s*\[at\]\s*', '@'),
        (r'\s*\(at\)\s*', '@'),
        (r'\s*\[\s*at\s*\]\s*', '@'),
        (r'\s*\(\s*at\s*\)\s*', '@'),
        (r'\s+at\s+', '@'),
        (r'\s*@\s*', '@'),  # @ etrafındaki boşlukları temizle
        # . yerine kullanılanlar
        (r'\s*\[dot\]\s*', '.'),
        (r'\s*\(dot\)\s*', '.'),
        (r'\s*\[\s*dot\s*\]\s*', '.'),
        (r'\s*\(\s*dot\s*\)\s*', '.'),
        (r'\s+dot\s+', '.'),
        # Türkçe versiyonlar
        (r'\s*\[nokta\]\s*', '.'),
        (r'\s*\(nokta\)\s*', '.'),
        (r'\s+nokta\s+', '.'),
    ]
    
    def __init__(self):
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) 
                                 for pattern in self.EMAIL_PATTERNS]
    
    def extract_emails(self, text: str, html: str = None) -> Set[str]:
        """
        Metin ve HTML içeriğinden email adresleri çıkarır
        
        Args:
            text: Düz metin içeriği
            html: HTML içeriği (opsiyonel)
        
        Returns:
            Bulunan email adreslerinin seti
        """
        emails = set()
        
        # Metni URL-decode et
        text = unquote(text)
        
        # Standart email pattern'leri ile ara
        for pattern in self.compiled_patterns:
            matches = pattern.findall(text)
            for match in matches:
                # Eğer tuple dönerse (grup yakalama) ilk elemanı al
                email = match[0] if isinstance(match, tuple) else match
                email = email.lower().strip()
                emails.add(email)
        
        # HTML varsa, mailto linklerini ayrıca kontrol et
        if html:
            mailto_pattern = re.compile(r'href=["\']mailto:([^"\']+)["\']', re.IGNORECASE)
            mailto_matches = mailto_pattern.findall(html)
            for email in mailto_matches:
                # Query string parametrelerini temizle (?subject=... gibi)
                email = email.split('?')[0].lower().strip()
                emails.add(email)
        
        # Gizlenmiş (obfuscated) emailleri bulmaya çalış
        obfuscated_emails = self._find_obfuscated_emails(text)
        emails.update(obfuscated_emails)
        
        # Temizlenmiş emailleri döndür
        return self._clean_emails(emails)
    
    def _find_obfuscated_emails(self, text: str) -> Set[str]:
        """
        Gizlenmiş email adreslerini bulur
        Örnek: info [at] domain [dot] com -> info@domain.com
        """
        emails = set()
        modified_text = text.lower()
        
        # Tüm obfuscation pattern'lerini temizle
        for pattern, replacement in self.OBFUSCATED_PATTERNS:
            modified_text = re.sub(pattern, replacement, modified_text, flags=re.IGNORECASE)
        
        # Temizlenmiş metinde email ara
        for pattern in self.compiled_patterns:
            matches = pattern.findall(modified_text)
            for match in matches:
                email = match[0] if isinstance(match, tuple) else match
                emails.add(email.lower().strip())
        
        return emails
    
    def _clean_emails(self, emails: Set[str]) -> Set[str]:
        """
        Email listesini temizler ve geçersiz olanları kaldırır
        """
        cleaned = set()
        
        for email in emails:
            # Temel temizlik
            email = email.strip().lower()
            email = email.rstrip('.,;:!?')  # Sonundaki noktalama işaretlerini temizle
            
            # Çok kısa veya çok uzun emailler
            if len(email) < 6 or len(email) > 254:
                continue
            
            # @ işareti kontrolü
            if email.count('@') != 1:
                continue
            
            # Domain kontrolü
            local, domain = email.split('@')
            if not local or not domain:
                continue
            
            # Domain'de en az bir nokta olmalı
            if '.' not in domain:
                continue
            
            # Geçersiz karakterler
            if re.search(r'[<>{}()\[\]\\,;:\s]', email):
                continue
            
            # TLD (Top Level Domain) kontrolü
            tld = domain.split('.')[-1]
            if len(tld) < 2 or not tld.isalpha():
                continue
            
            cleaned.add(email)
        
        return cleaned
    
    def extract_from_soup(self, soup) -> Set[str]:
        """
        BeautifulSoup objesinden email çıkarır
        
        Args:
            soup: BeautifulSoup objesi
        
        Returns:
            Bulunan email adreslerinin seti
        """
        emails = set()
        
        # 1. Tüm metinden email çıkar
        text = soup.get_text(separator=' ', strip=True)
        html = str(soup)
        basic_emails = self.extract_emails(text, html)
        emails.update(basic_emails)
        
        # 2. Özel HTML elementlerinden email ara
        # href="mailto:..." linkler
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.startswith('mailto:'):
                email = href.replace('mailto:', '').split('?')[0].strip()
                if email:
                    emails.add(email.lower())
        
        # 3. data-email gibi özel attributelerden
        for element in soup.find_all(attrs={'data-email': True}):
            email = element.get('data-email', '').strip()
            if email:
                emails.add(email.lower())
        
        # 4. Email içeren class veya id'lere sahip elementler
        for element in soup.find_all(class_=re.compile(r'email|contact|mail', re.I)):
            element_text = element.get_text(strip=True)
            element_emails = self.extract_emails(element_text)
            emails.update(element_emails)
        
        # 5. Meta taglerdeki emailler
        for meta in soup.find_all('meta'):
            content = meta.get('content', '')
            if '@' in content:
                meta_emails = self.extract_emails(content)
                emails.update(meta_emails)
        
        # Temizle ve döndür
        return self._clean_emails(emails)


# Test fonksiyonu
if __name__ == "__main__":
    extractor = EmailExtractor()
    
    test_text = """
    Contact us at info@example.com or support@cybersecurity.com
    You can also reach john.doe@company.org
    Email: sales [at] business [dot] net
    mailto:admin@test.com
    """
    
    emails = extractor.extract_emails(test_text)
    print("Bulunan emailler:")
    for email in emails:
        print(f"  - {email}")

