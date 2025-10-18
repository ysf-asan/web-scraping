# Email Scraper

Web sitelerinden email adresleri toplayan, doğrulayan ve saklayan bir araç.

## Kurulum

Gerekli paketleri yükleyin:

```bash
pip install -r requirements.txt
```

## Kullanım

Programı başlatın:

```bash
python main.py
```

Menüden istediğiniz işlemi seçin. Tek bir site tarayabilir veya birden fazla domain'i aynı anda işleyebilirsiniz.

### Temel işlevler

- **Tek domain tarama**: Bir web sitesini baştan sona tarar
- **Çoklu domain**: Birden fazla siteyi sırayla tarar
- **İstatistikler**: Ne kadar email bulundu, hangi sitelerden geldi vs.
- **CSV export**: Tüm verileri Excel'de açabileceğiniz formatta kaydeder

### Ayarlar

`config.py` dosyasından temel ayarları değiştirebilirsiniz:

```python
MAX_DEPTH = 3                  # Kaç seviye derine insin
MAX_PAGES_PER_DOMAIN = 50      # Bir siteden max kaç sayfa taransın
REQUEST_DELAY = 1              # Sayfalar arası bekleme süresi (saniye)
VERIFY_MX_RECORDS = True       # Email doğrulama açık mı
```

İlk kullanımda `VERIFY_MX_RECORDS = False` yapmanızı öneririm, yokasıl yavaş çalışıyor.

## Nasıl çalışır?

Program verdiğiniz domain'i gezmeye başlar. Her sayfada email pattern'leri arar. Bulduğu emailleri doğrular ve SQLite veritabanına kaydeder. 

Aşağıdaki formatlardaki emailleri yakalayabiliyor:

- Normal: `info@example.com`
- Mailto linkleri: `<a href="mailto:...">` 
- Gizlenmiş: `info [at] example [dot] com`

Bulunan emailler tekrar taranmaz, aynı URL'ler de bir kez işlenir.

## Veritabanı

Veriler `data/emails.db` dosyasında saklanıyor. Her email için şu bilgiler tutuluyor:

- Email adresi
- Nereden bulundu (URL)
- Hangi domain'e ait
- Ne zaman bulundu
- Kurumsal mı kişisel mi (gmail, yahoo gibi servisler kişisel sayılır)

CSV export yapınca `data/emails_export.csv` oluşuyor.

## İpuçları

Contact, about, team gibi sayfalarda daha çok email bulursunuz. Ana sayfada genelde bulunmuyor.

Eğer JavaScript ile yüklenen bir siteyse (modern SPA'lar mesela) bu araç çalışmaz. Çünkü sadece HTML'i parse ediyor, JavaScript çalıştırmıyor.

Rate limiting ayarlarını düşük tutun ki siteler engelemesin. `REQUEST_DELAY`'i 1-2 saniye civarında tutmak iyi.

## Sorun giderme

**ModuleNotFoundError**: `pip install -r requirements.txt` çalıştırın

**Çok yavaş**: `config.py`'de `VERIFY_MX_RECORDS = False` yapın

**Email bulamıyor**: 
- Daha derine inin (`MAX_DEPTH = 4`)
- Daha fazla sayfa tarayın (`MAX_PAGES_PER_DOMAIN = 100`)
- Contact/about gibi sayfaları direkt deneyin

**Timeout**: `REQUEST_TIMEOUT` değerini artırın

## Yasal kullanım

Bu proje tamamen yasal çerçevede hazırlanmıştır ve sadece aşağıdaki amaçlar için kullanılmalıdır:

- **Kendi web sitelerinizi** test etmek
- **İzin alınmış** araştırma projeleri
- **Kamuya açık** verilerin toplanması (robots.txt'e uygun şekilde)
- **Eğitim ve öğrenme** amaçlı kullanım

### Yasal gereksinimlere uyum

Program, web scraping'in yasal olduğu durumlarda kullanılmak üzere tasarlanmıştır:

1. **robots.txt'e saygı**: Siteler hangi içeriklerin taranabileceğini robots.txt'de belirtir
2. **Rate limiting**: Sunuculara zarar vermemek için istekler arasında bekleme süresi var
3. **User-Agent bildirimi**: Program kendini bot olarak tanıtır
4. **GDPR/KVKK uyumu**: Toplanan veriler sorumlu şekilde saklanmalı

### Yasaklanan kullanımlar

Bu aracı şu amaçlarla **kesinlikle kullanmayın**:

- Spam email göndermek
- İzinsiz pazarlama listeleri oluşturmak
- Kişisel verileri satmak veya paylaşmak
- Yasal olmayan veri toplama
- Sitelerin hizmet şartlarını ihlal etmek
- Otomatik sistemleri aşırı yüklemek

### Sorumluluk

Bu aracı kullanarak:

- Web sitelerinin kullanım koşullarına uyacağınızı
- Toplanan verileri yasal amaçlarla kullanacağınızı
- Veri koruma yasalarına (GDPR, KVKK vb.) uyacağınızı
- Spam veya izinsiz iletişim yapmayacağınızı kabul edersiniz.

Kullanıcı, bu aracın kullanımından doğacak her türlü yasal sorumluluktan kendisi sorumludur. Geliştirici, aracın kötüye kullanımından sorumlu değildir.

**Önemli**: Email toplamak yasal olsa bile, bu emaillere izinsiz mail göndermek yasa dışıdır. CAN-SPAM (ABD), GDPR (AB), KVKK (Türkiye) gibi düzenlemeler ağır cezalar öngörür.

## Yapı

- `config.py` - Tüm ayarlar
- `email_extractor.py` - Email pattern'lerini bulur
- `validator.py` - Email doğrulama (format, MX kaydı vb.)
- `database.py` - SQLite veritabanı işlemleri
- `scraper.py` - Web crawling mantığı
- `main.py` - Kullanıcı arayüzü

Her modül bağımsız çalışır, dilersen sadece extractor'ı kullanabilirsin:

```python
from email_extractor import EmailExtractor

extractor = EmailExtractor()
text = "Contact: info@example.com"
emails = extractor.extract_emails(text)
print(emails)
```

## Notlar

Proje Python 3.8+ gerektirir. Windows, Linux, macOS'ta çalışır.

Veritabanı otomatik oluşur, manuel bir şey yapmanıza gerek yok.

İstatistikler her tarama sonrası güncellenir. İstediğiniz zaman menüden bakabilirsiniz.

