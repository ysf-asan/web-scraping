# -*- coding: utf-8 -*-
"""
Database Modülü
Email verilerini SQLite veritabanında saklar
"""

import sqlite3
import csv
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
import config


class EmailDatabase:
    """Email veritabanı yönetim sınıfı"""
    
    def __init__(self, db_path: Path = None):
        self.db_path = db_path or config.DATABASE_PATH
        self._init_database()
    
    def _init_database(self):
        """Veritabanını ve tabloları oluşturur"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Emails tablosu
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                domain TEXT NOT NULL,
                source_url TEXT NOT NULL,
                source_domain TEXT NOT NULL,
                date_found TEXT NOT NULL,
                is_corporate INTEGER DEFAULT 0,
                is_validated INTEGER DEFAULT 0,
                validation_status TEXT,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Domains tablosu (istatistik için)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS domains (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT UNIQUE NOT NULL,
                email_count INTEGER DEFAULT 0,
                last_scraped TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Scraped URLs tablosu (tekrar taramayı önlemek için)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scraped_urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                scraped_at TEXT DEFAULT CURRENT_TIMESTAMP,
                emails_found INTEGER DEFAULT 0
            )
        ''')
        
        # İndeksler
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_email ON emails(email)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_domain ON emails(domain)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_source_domain ON emails(source_domain)')
        
        conn.commit()
        conn.close()
    
    def email_exists(self, email: str) -> bool:
        """Email'in veritabanında olup olmadığını kontrol eder"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM emails WHERE email = ?', (email.lower(),))
        count = cursor.fetchone()[0]
        
        conn.close()
        return count > 0
    
    def url_scraped(self, url: str) -> bool:
        """URL'nin daha önce taranıp taranmadığını kontrol eder"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM scraped_urls WHERE url = ?', (url,))
        count = cursor.fetchone()[0]
        
        conn.close()
        return count > 0
    
    def add_email(self, email: str, source_url: str, source_domain: str,
                  is_corporate: bool = False, is_validated: bool = False,
                  validation_status: str = None, notes: str = None) -> bool:
        """
        Veritabanına yeni email ekler
        
        Returns:
            True: Email eklendi
            False: Email zaten var
        """
        if self.email_exists(email):
            return False
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Email domain'ini çıkar
        email_domain = email.split('@')[1] if '@' in email else ''
        
        try:
            cursor.execute('''
                INSERT INTO emails (email, domain, source_url, source_domain, 
                                  date_found, is_corporate, is_validated, 
                                  validation_status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                email.lower(),
                email_domain,
                source_url,
                source_domain,
                datetime.now().isoformat(),
                int(is_corporate),
                int(is_validated),
                validation_status,
                notes
            ))
            
            # Domain istatistiğini güncelle
            cursor.execute('''
                INSERT INTO domains (domain, email_count, last_scraped)
                VALUES (?, 1, ?)
                ON CONFLICT(domain) DO UPDATE SET
                    email_count = email_count + 1,
                    last_scraped = ?
            ''', (source_domain, datetime.now().isoformat(), datetime.now().isoformat()))
            
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()
    
    def mark_url_scraped(self, url: str, emails_found: int = 0):
        """URL'yi tarandı olarak işaretler"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO scraped_urls (url, emails_found)
                VALUES (?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    scraped_at = CURRENT_TIMESTAMP,
                    emails_found = ?
            ''', (url, emails_found, emails_found))
            
            conn.commit()
        finally:
            conn.close()
    
    def get_all_emails(self) -> List[Dict]:
        """Tüm emailleri döndürür"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM emails ORDER BY created_at DESC')
        rows = cursor.fetchall()
        
        emails = [dict(row) for row in rows]
        conn.close()
        
        return emails
    
    def get_stats(self) -> Dict:
        """Veritabanı istatistiklerini döndürür"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Toplam email sayısı
        cursor.execute('SELECT COUNT(*) FROM emails')
        total_emails = cursor.fetchone()[0]
        
        # Toplam domain sayısı
        cursor.execute('SELECT COUNT(DISTINCT domain) FROM emails')
        total_domains = cursor.fetchone()[0]
        
        # Kurumsal email sayısı
        cursor.execute('SELECT COUNT(*) FROM emails WHERE is_corporate = 1')
        corporate_emails = cursor.fetchone()[0]
        
        # Doğrulanmış email sayısı
        cursor.execute('SELECT COUNT(*) FROM emails WHERE is_validated = 1')
        validated_emails = cursor.fetchone()[0]
        
        # Taranan URL sayısı
        cursor.execute('SELECT COUNT(*) FROM scraped_urls')
        scraped_urls = cursor.fetchone()[0]
        
        # En çok email bulunan domainler
        cursor.execute('''
            SELECT domain, email_count 
            FROM domains 
            ORDER BY email_count DESC 
            LIMIT 10
        ''')
        top_domains = cursor.fetchall()
        
        conn.close()
        
        return {
            'total_emails': total_emails,
            'total_domains': total_domains,
            'corporate_emails': corporate_emails,
            'validated_emails': validated_emails,
            'scraped_urls': scraped_urls,
            'top_domains': top_domains
        }
    
    def export_to_csv(self, output_path: Path = None) -> str:
        """Emailleri CSV dosyasına export eder"""
        output_path = output_path or config.EXPORT_CSV_PATH
        
        emails = self.get_all_emails()
        
        if not emails:
            return "Henüz email bulunamadı."
        
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = emails[0].keys()
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            writer.writerows(emails)
        
        return f"{len(emails)} email {output_path} dosyasına export edildi."


# Test fonksiyonu
if __name__ == "__main__":
    db = EmailDatabase()
    
    # Test email ekle
    test_added = db.add_email(
        email="test@example.com",
        source_url="https://example.com/contact",
        source_domain="example.com",
        is_corporate=True,
        is_validated=True,
        validation_status="Geçerli"
    )
    
    print(f"Email eklendi: {test_added}")
    
    # İstatistikleri göster
    stats = db.get_stats()
    print("\nVeritabanı İstatistikleri:")
    print(f"  Toplam Email: {stats['total_emails']}")
    print(f"  Toplam Domain: {stats['total_domains']}")
    print(f"  Kurumsal Email: {stats['corporate_emails']}")
    print(f"  Taranan URL: {stats['scraped_urls']}")

