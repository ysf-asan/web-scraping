# -*- coding: utf-8 -*-
"""
Email Scraper - Ana Program
Web sitelerinden email adresleri toplar, doğrular ve kaydeder

Kullanım:
    python main.py
"""

import sys
import time
from datetime import datetime
from colorama import init, Fore, Style
from pathlib import Path

import config
from scraper import WebScraper
from database import EmailDatabase

# Colorama'yı başlat (Windows için)
init(autoreset=True)


class EmailScraperApp:
    """Ana uygulama sınıfı"""
    
    def __init__(self):
        self.scraper = WebScraper()
        self.database = EmailDatabase()
    
    def print_header(self):
        """Başlık banner'ını yazdırır"""
        print(f"\n{Fore.CYAN}{'='*70}")
        print(f"{Fore.CYAN}  📧 EMAIL SCRAPER - Web Sitelerinden Email Toplama Sistemi")
        print(f"{Fore.CYAN}{'='*70}{Style.RESET_ALL}\n")
    
    def print_menu(self):
        """Ana menüyü yazdırır"""
        print(f"\n{Fore.YELLOW}📋 ANA MENÜ:{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}1.{Style.RESET_ALL} Tek Domain Tara")
        print(f"  {Fore.GREEN}2.{Style.RESET_ALL} Çoklu Domain Tara")
        print(f"  {Fore.GREEN}3.{Style.RESET_ALL} İstatistikleri Görüntüle")
        print(f"  {Fore.GREEN}4.{Style.RESET_ALL} CSV'ye Export Et")
        print(f"  {Fore.GREEN}5.{Style.RESET_ALL} Ayarları Göster")
        print(f"  {Fore.GREEN}6.{Style.RESET_ALL} Veritabanını Temizle")
        print(f"  {Fore.GREEN}0.{Style.RESET_ALL} Çıkış")
        print()
    
    def get_target_domains(self) -> list:
        """Kullanıcıdan hedef domain listesi alır"""
        print(f"\n{Fore.YELLOW}🎯 HEDEF BELİRLEME{Style.RESET_ALL}")
        print("Domain listesini girin (virgülle ayırın):")
        print("Örnek: example.com, cybersecurity.com, startup.io")
        print()
        
        domains_input = input("➜ Domainler: ").strip()
        
        if not domains_input:
            print(f"{Fore.RED}❌ Domain girilmedi!{Style.RESET_ALL}")
            return []
        
        # Virgülle ayır ve temizle
        domains = [d.strip() for d in domains_input.split(',')]
        domains = [d for d in domains if d]  # Boş olanları filtrele
        
        # http:// veya https:// varsa kaldır
        cleaned_domains = []
        for domain in domains:
            domain = domain.replace('http://', '').replace('https://', '')
            domain = domain.split('/')[0]  # Path'i kaldır
            cleaned_domains.append(domain)
        
        return cleaned_domains
    
    def get_scraping_params(self):
        """Kullanıcıdan scraping parametrelerini alır"""
        print(f"\n{Fore.YELLOW}⚙️ TARAMA AYARLARI{Style.RESET_ALL}")
        
        # Max depth
        try:
            depth_input = input(f"Maksimum derinlik [{config.MAX_DEPTH}]: ").strip()
            max_depth = int(depth_input) if depth_input else config.MAX_DEPTH
        except:
            max_depth = config.MAX_DEPTH
        
        # Max pages
        try:
            pages_input = input(f"Domain başına maksimum sayfa [{config.MAX_PAGES_PER_DOMAIN}]: ").strip()
            max_pages = int(pages_input) if pages_input else config.MAX_PAGES_PER_DOMAIN
        except:
            max_pages = config.MAX_PAGES_PER_DOMAIN
        
        return max_depth, max_pages
    
    def option_single_domain(self):
        """Tek domain tarama"""
        domains = self.get_target_domains()
        
        if not domains:
            return
        
        domain = domains[0]
        max_depth, max_pages = self.get_scraping_params()
        
        print(f"\n{Fore.CYAN}🚀 Tarama başlatılıyor...{Style.RESET_ALL}")
        
        start_time = time.time()
        
        # https:// ekle
        start_url = f"https://{domain}"
        
        try:
            self.scraper.crawl_website(start_url, max_depth=max_depth, max_pages=max_pages)
            
            elapsed_time = time.time() - start_time
            
            # Özet
            summary = self.scraper.get_summary()
            
            print(f"\n{Fore.GREEN}✅ TARAMA TAMAMLANDI!{Style.RESET_ALL}")
            print(f"⏱ Süre: {elapsed_time:.2f} saniye")
            print(f"📄 Ziyaret edilen sayfa: {summary['visited_urls']}")
            print(f"📧 Bulunan email: {summary['found_emails']}")
            
            # Otomatik export
            if config.AUTO_EXPORT_CSV and summary['found_emails'] > 0:
                self.database.export_to_csv()
                print(f"\n💾 Veriler otomatik olarak CSV'ye export edildi: {config.EXPORT_CSV_PATH}")
        
        except KeyboardInterrupt:
            print(f"\n\n{Fore.YELLOW}⚠ Kullanıcı tarafından durduruldu!{Style.RESET_ALL}")
        except Exception as e:
            print(f"\n{Fore.RED}❌ Hata oluştu: {str(e)}{Style.RESET_ALL}")
    
    def option_multiple_domains(self):
        """Çoklu domain tarama"""
        domains = self.get_target_domains()
        
        if not domains:
            return
        
        print(f"\n{Fore.CYAN}✅ Toplam {len(domains)} domain taranacak:{Style.RESET_ALL}")
        for i, domain in enumerate(domains, 1):
            print(f"  {i}. {domain}")
        
        max_depth, max_pages = self.get_scraping_params()
        
        confirm = input(f"\n{Fore.YELLOW}Taramayı başlatmak istiyor musunuz? (E/H): {Style.RESET_ALL}").strip().upper()
        
        if confirm != 'E':
            print("İptal edildi.")
            return
        
        print(f"\n{Fore.CYAN}🚀 Tarama başlatılıyor...{Style.RESET_ALL}")
        
        start_time = time.time()
        
        try:
            # Her domain için parametreleri ayarla
            original_depth = config.MAX_DEPTH
            original_pages = config.MAX_PAGES_PER_DOMAIN
            
            config.MAX_DEPTH = max_depth
            config.MAX_PAGES_PER_DOMAIN = max_pages
            
            self.scraper.scrape_multiple_domains(domains)
            
            # Ayarları geri yükle
            config.MAX_DEPTH = original_depth
            config.MAX_PAGES_PER_DOMAIN = original_pages
            
            elapsed_time = time.time() - start_time
            
            # Özet
            summary = self.scraper.get_summary()
            
            print(f"\n{Fore.GREEN}✅ TÜM DOMAINLER TARAMASI TAMAMLANDI!{Style.RESET_ALL}")
            print(f"⏱ Toplam süre: {elapsed_time:.2f} saniye")
            print(f"📄 Toplam ziyaret edilen sayfa: {summary['visited_urls']}")
            print(f"📧 Toplam bulunan email: {summary['found_emails']}")
            
            # Otomatik export
            if config.AUTO_EXPORT_CSV and summary['found_emails'] > 0:
                self.database.export_to_csv()
                print(f"\n💾 Veriler otomatik olarak CSV'ye export edildi: {config.EXPORT_CSV_PATH}")
        
        except KeyboardInterrupt:
            print(f"\n\n{Fore.YELLOW}⚠ Kullanıcı tarafından durduruldu!{Style.RESET_ALL}")
        except Exception as e:
            print(f"\n{Fore.RED}❌ Hata oluştu: {str(e)}{Style.RESET_ALL}")
    
    def option_show_stats(self):
        """İstatistikleri göster"""
        print(f"\n{Fore.CYAN}📊 VERİTABANI İSTATİSTİKLERİ{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*70}{Style.RESET_ALL}")
        
        stats = self.database.get_stats()
        
        print(f"\n{Fore.GREEN}📧 Email İstatistikleri:{Style.RESET_ALL}")
        print(f"  Toplam Email: {stats['total_emails']}")
        print(f"  Kurumsal Email: {stats['corporate_emails']}")
        print(f"  Doğrulanmış Email: {stats['validated_emails']}")
        print(f"  Benzersiz Domain: {stats['total_domains']}")
        
        print(f"\n{Fore.GREEN}🌐 Tarama İstatistikleri:{Style.RESET_ALL}")
        print(f"  Taranan URL: {stats['scraped_urls']}")
        
        if stats['top_domains']:
            print(f"\n{Fore.GREEN}🏆 En Çok Email Bulunan Domainler:{Style.RESET_ALL}")
            for i, (domain, count) in enumerate(stats['top_domains'], 1):
                print(f"  {i}. {domain}: {count} email")
        
        print()
    
    def option_export_csv(self):
        """CSV'ye export et"""
        print(f"\n{Fore.CYAN}💾 CSV EXPORT{Style.RESET_ALL}")
        
        output_path = input(f"Export dosya yolu [{config.EXPORT_CSV_PATH}]: ").strip()
        
        if not output_path:
            output_path = config.EXPORT_CSV_PATH
        else:
            output_path = Path(output_path)
        
        print(f"\n⏳ Export ediliyor...")
        
        try:
            result = self.database.export_to_csv(output_path)
            print(f"{Fore.GREEN}✅ {result}{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Export hatası: {str(e)}{Style.RESET_ALL}")
    
    def option_show_settings(self):
        """Ayarları göster"""
        print(f"\n{Fore.CYAN}⚙️ MEVCUT AYARLAR{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*70}{Style.RESET_ALL}")
        
        print(f"\n{Fore.GREEN}Tarama Ayarları:{Style.RESET_ALL}")
        print(f"  Maksimum Derinlik: {config.MAX_DEPTH}")
        print(f"  Domain Başına Maks. Sayfa: {config.MAX_PAGES_PER_DOMAIN}")
        print(f"  İstek Timeout: {config.REQUEST_TIMEOUT} saniye")
        print(f"  İstek Gecikmesi: {config.REQUEST_DELAY} saniye")
        print(f"  Eşzamanlı İstek: {config.MAX_CONCURRENT_REQUESTS}")
        
        print(f"\n{Fore.GREEN}Doğrulama Ayarları:{Style.RESET_ALL}")
        print(f"  MX Kaydı Kontrolü: {'Açık' if config.VERIFY_MX_RECORDS else 'Kapalı'}")
        print(f"  Geçici Email Engelleme: {'Açık' if config.BLOCK_TEMP_EMAILS else 'Kapalı'}")
        
        print(f"\n{Fore.GREEN}Dosya Yolları:{Style.RESET_ALL}")
        print(f"  Veritabanı: {config.DATABASE_PATH}")
        print(f"  CSV Export: {config.EXPORT_CSV_PATH}")
        print(f"  Log Dosyası: {config.LOG_FILE}")
        
        print()
    
    def option_clear_database(self):
        """Veritabanını temizle"""
        print(f"\n{Fore.RED}⚠️  UYARI: VERİTABANI TEMİZLEME{Style.RESET_ALL}")
        print("Bu işlem tüm verileri silecektir!")
        
        confirm = input(f"\nDevam etmek istiyor musunuz? (EVET yazın): ").strip()
        
        if confirm == "EVET":
            try:
                config.DATABASE_PATH.unlink()
                print(f"{Fore.GREEN}✅ Veritabanı silindi ve yeniden oluşturulacak.{Style.RESET_ALL}")
                self.database = EmailDatabase()  # Yeniden oluştur
            except Exception as e:
                print(f"{Fore.RED}❌ Hata: {str(e)}{Style.RESET_ALL}")
        else:
            print("İptal edildi.")
    
    def run(self):
        """Ana program döngüsü"""
        self.print_header()
        
        # Başlangıç istatistikleri
        stats = self.database.get_stats()
        if stats['total_emails'] > 0:
            print(f"{Fore.GREEN}💾 Veritabanında {stats['total_emails']} email mevcut{Style.RESET_ALL}")
        
        while True:
            self.print_menu()
            
            choice = input(f"{Fore.YELLOW}Seçiminiz: {Style.RESET_ALL}").strip()
            
            if choice == '1':
                self.option_single_domain()
            elif choice == '2':
                self.option_multiple_domains()
            elif choice == '3':
                self.option_show_stats()
            elif choice == '4':
                self.option_export_csv()
            elif choice == '5':
                self.option_show_settings()
            elif choice == '6':
                self.option_clear_database()
            elif choice == '0':
                print(f"\n{Fore.CYAN}👋 Görüşmek üzere!{Style.RESET_ALL}\n")
                break
            else:
                print(f"{Fore.RED}❌ Geçersiz seçim!{Style.RESET_ALL}")
            
            # Menüye dönmeden önce bekle
            input(f"\n{Fore.YELLOW}Devam etmek için Enter'a basın...{Style.RESET_ALL}")


def main():
    """Ana fonksiyon"""
    try:
        app = EmailScraperApp()
        app.run()
    except KeyboardInterrupt:
        print(f"\n\n{Fore.YELLOW}⚠ Program sonlandırıldı.{Style.RESET_ALL}\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Fore.RED}❌ Kritik hata: {str(e)}{Style.RESET_ALL}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()

