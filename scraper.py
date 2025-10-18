# -*- coding: utf-8 -*-
"""
Web Scraper Modülü
Web sitelerini tarayıp email adresleri toplar
"""

import requests
import time
import random
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from typing import Set, List, Dict
from collections import deque
import re

import config
from email_extractor import EmailExtractor
from validator import EmailValidator
from database import EmailDatabase


class WebScraper:
    """Web scraping ve crawling sınıfı"""
    
    def __init__(self):
        self.extractor = EmailExtractor()
        self.validator = EmailValidator()
        self.database = EmailDatabase()
        
        self.visited_urls = set()
        self.found_emails = set()
        self.session = requests.Session()
        
    def _get_random_user_agent(self) -> str:
        """Rastgele user agent döndürür"""
        return random.choice(config.USER_AGENTS)
    
    def _is_valid_url(self, url: str) -> bool:
        """URL'nin geçerli olup olmadığını kontrol eder"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def _should_skip_url(self, url: str) -> bool:
        """URL'nin atlanması gerekip gerekmediğini kontrol eder"""
        # Dosya uzantıları
        skip_extensions = [
            '.jpg', '.jpeg', '.png', '.gif', '.pdf', '.zip',
            '.mp4', '.avi', '.mp3', '.css', '.js', '.ico',
            '.xml', '.svg', '.woff', '.ttf', '.eot'
        ]
        
        url_lower = url.lower()
        return any(url_lower.endswith(ext) for ext in skip_extensions)
    
    def _is_relevant_page(self, url: str, soup: BeautifulSoup) -> bool:
        """
        Sayfanın email içerme olasılığı yüksek olup olmadığını kontrol eder
        """
        url_lower = url.lower()
        
        # URL'de anahtar kelime var mı?
        for keyword in config.TARGET_KEYWORDS:
            if keyword in url_lower:
                return True
        
        # Sayfa başlığında anahtar kelime var mı?
        if soup.title:
            title_lower = soup.title.string.lower() if soup.title.string else ""
            for keyword in config.TARGET_KEYWORDS:
                if keyword in title_lower:
                    return True
        
        # Sayfada belirli HTML elemanları var mı?
        # (contact form, email link, vb.)
        contact_indicators = soup.find_all(['a'], href=re.compile(r'mailto:', re.I))
        if contact_indicators:
            return True
        
        return False
    
    def fetch_page(self, url: str) -> tuple[str, BeautifulSoup]:
        """
        Sayfayı indirir ve BeautifulSoup objesi döndürür
        
        Returns:
            (html_content, soup_object)
        """
        try:
            headers = {
                'User-Agent': self._get_random_user_agent(),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            
            response = self.session.get(
                url,
                headers=headers,
                timeout=config.REQUEST_TIMEOUT,
                allow_redirects=True
            )
            
            response.raise_for_status()
            
            # BeautifulSoup ile parse et
            soup = BeautifulSoup(response.content, 'html.parser')
            
            return response.text, soup
            
        except Exception as e:
            print(f"  ⚠ Sayfa indirilemedi: {url} - {str(e)}")
            return None, None
    
    def extract_links(self, url: str, soup: BeautifulSoup, base_domain: str) -> Set[str]:
        """
        Sayfadaki linkleri çıkarır ve filtreleyerek döndürür
        
        Args:
            url: Mevcut sayfa URL'i
            soup: BeautifulSoup objesi
            base_domain: Ana domain (sadece bu domain içindeki linkler toplanır)
        
        Returns:
            Link setleri
        """
        links = set()
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            
            # Tam URL'ye çevir
            full_url = urljoin(url, href)
            
            # Fragment'ı (#...) kaldır
            full_url = full_url.split('#')[0]
            
            # Geçerli URL mi?
            if not self._is_valid_url(full_url):
                continue
            
            # Aynı domain'de mi?
            if urlparse(full_url).netloc != base_domain:
                continue
            
            # Atlanması gereken dosya mı?
            if self._should_skip_url(full_url):
                continue
            
            links.add(full_url)
        
        return links
    
    def scrape_page(self, url: str) -> Set[str]:
        """
        Tek bir sayfayı tarar ve email adreslerini çıkarır
        
        Returns:
            Bulunan email adresleri seti
        """
        print(f"\n🔍 Taranıyor: {url}")
        
        # Daha önce tarandı mı?
        if self.database.url_scraped(url):
            print("  ⏭ Bu URL daha önce tarandı, atlanıyor...")
            return set()
        
        # Sayfayı indir
        html, soup = self.fetch_page(url)
        
        if not html or not soup:
            self.database.mark_url_scraped(url, 0)
            return set()
        
        # Email adreslerini çıkar
        emails = self.extractor.extract_from_soup(soup)
        
        # Domain bilgisi
        source_domain = urlparse(url).netloc
        
        # Her emaili doğrula ve kaydet
        valid_emails = set()
        for email in emails:
            # Daha önce bulundu mu?
            if email in self.found_emails:
                continue
            
            # Doğrulama yap
            is_valid, validation_msg = self.validator.validate(email)
            
            if is_valid:
                is_corporate = self.validator.is_corporate_email(email)
                
                # Veritabanına ekle
                added = self.database.add_email(
                    email=email,
                    source_url=url,
                    source_domain=source_domain,
                    is_corporate=is_corporate,
                    is_validated=True,
                    validation_status=validation_msg
                )
                
                if added:
                    self.found_emails.add(email)
                    valid_emails.add(email)
                    
                    corp_tag = "🏢" if is_corporate else "👤"
                    print(f"  ✅ {corp_tag} Email bulundu: {email}")
        
        # URL'yi tarandı olarak işaretle
        self.database.mark_url_scraped(url, len(valid_emails))
        
        if not valid_emails:
            print("  ℹ Bu sayfada email bulunamadı")
        
        return valid_emails
    
    def crawl_website(self, start_url: str, max_depth: int = None, max_pages: int = None):
        """
        Bir web sitesini BFS (Breadth-First Search) ile tarar
        
        Args:
            start_url: Başlangıç URL'i
            max_depth: Maksimum tarama derinliği
            max_pages: Maksimum sayfa sayısı
        """
        max_depth = max_depth or config.MAX_DEPTH
        max_pages = max_pages or config.MAX_PAGES_PER_DOMAIN
        
        # Domain'i al
        base_domain = urlparse(start_url).netloc
        
        print(f"\n{'='*70}")
        print(f"🚀 Crawling başlatılıyor: {base_domain}")
        print(f"📊 Ayarlar: Max Derinlik={max_depth}, Max Sayfa={max_pages}")
        print(f"{'='*70}")
        
        # BFS için queue
        queue = deque([(start_url, 0)])  # (url, depth)
        pages_crawled = 0
        
        while queue and pages_crawled < max_pages:
            url, depth = queue.popleft()
            
            # Maksimum derinliğe ulaşıldı mı?
            if depth > max_depth:
                continue
            
            # Zaten ziyaret edildi mi?
            if url in self.visited_urls:
                continue
            
            self.visited_urls.add(url)
            pages_crawled += 1
            
            print(f"\n📄 Sayfa {pages_crawled}/{max_pages} (Derinlik: {depth})")
            
            # Sayfayı tara
            self.scrape_page(url)
            
            # Sayfayı indir (link çıkarmak için)
            html, soup = self.fetch_page(url)
            
            if soup:
                # Linkleri çıkar
                links = self.extract_links(url, soup, base_domain)
                
                # Queue'ya ekle
                for link in links:
                    if link not in self.visited_urls:
                        queue.append((link, depth + 1))
            
            # Bekleme süresi (rate limiting)
            time.sleep(config.REQUEST_DELAY)
        
        print(f"\n{'='*70}")
        print(f"✅ Crawling tamamlandı!")
        print(f"📊 Toplam {pages_crawled} sayfa tarandı")
        print(f"📧 Toplam {len(self.found_emails)} email bulundu")
        print(f"{'='*70}\n")
    
    def scrape_multiple_domains(self, domains: List[str], keywords: List[str] = None):
        """
        Birden fazla domain'i tarar
        
        Args:
            domains: Taranacak domain listesi
            keywords: İlave anahtar kelimeler (opsiyonel)
        """
        print(f"\n🎯 {len(domains)} domain taranacak")
        
        for i, domain in enumerate(domains, 1):
            print(f"\n{'#'*70}")
            print(f"Domain {i}/{len(domains)}: {domain}")
            print(f"{'#'*70}")
            
            # Domain başına URL'ler oluştur
            urls_to_try = [
                f"https://{domain}",
                f"https://{domain}/contact",
                f"https://{domain}/about",
                f"https://{domain}/iletisim",
                f"https://{domain}/hakkimizda",
            ]
            
            # İlk erişilebilir URL'i bul
            start_url = None
            for url in urls_to_try:
                try:
                    response = self.session.head(url, timeout=5)
                    if response.status_code < 400:
                        start_url = url
                        break
                except:
                    continue
            
            if not start_url:
                print(f"⚠ {domain} erişilebilir değil, atlanıyor...")
                continue
            
            # Crawl başlat
            self.crawl_website(start_url)
            
            # Domainler arası bekleme
            if i < len(domains):
                time.sleep(config.REQUEST_DELAY * 2)
    
    def get_summary(self) -> Dict:
        """Tarama özetini döndürür"""
        return {
            'visited_urls': len(self.visited_urls),
            'found_emails': len(self.found_emails),
            'database_stats': self.database.get_stats()
        }


# Test fonksiyonu
if __name__ == "__main__":
    scraper = WebScraper()
    
    # Test URL
    test_url = "https://example.com"
    
    scraper.crawl_website(test_url, max_depth=2, max_pages=10)
    
    # Özet
    summary = scraper.get_summary()
    print("\n📊 TARAMA ÖZETİ:")
    print(f"  Ziyaret edilen URL: {summary['visited_urls']}")
    print(f"  Bulunan Email: {summary['found_emails']}")

