# sabah-mcp

**Sabah** (sabah.com.tr) için resmi olmayan, salt okunur MCP sunucusu — Türkiye'nin en büyük ulusal gazetelerinden biri (Turkuvaz Medya, 1985'ten beri; ayda ~18 milyon ziyaret, SEMrush Ekim 2026): son haberler, son dakika haberleri, bölüm listeleri, haber metinlerinin tamamı ve başlık araması.

mcp-name: io.github.mohammad-abbasi-sh/sabah-mcp

## Araçlar

| Araç | Ne yapar |
| --- | --- |
| `sabah_latest_news` | Google Haberler site haritasından son haberler (~775 güncel öğe): başlık, URL, bölüm, yayın tarihi. En yeniden eskiye. |
| `sabah_breaking_news` | Son dakika haberleri, saatleriyle birlikte: saat (SS:DD, Türkiye saati), tarih, kategori, başlık, URL. |
| `sabah_section_news` | Bir bölümün son haberleri (örn. `gundem`, `ekonomi`, `dunya`, `spor`, `magazin`, `yasam`): başlık + URL. |
| `sabah_get_article` | Bir haberin tam metni (URL veya yol): başlık, yazar, bölüm, yayın/değişiklik tarihleri, açıklama, tam metin, kelime sayısı, görsel URL'si, anahtar kelimeler. |
| `sabah_search_news` | Son haberlerde başlığa göre arama (Türkçe anahtar kelimeler, örn. `emekli`, `altın`, `deprem`). Site haritasındaki güncel öğeleri tarar. |
| `sabah_list_sections` | Doğrulanmış haber bölümleri (11 adet): Türkçe + İngilizce adlar, kısaltma (slug), URL. |
| `sabah_health` | Erişilebilirlik kontrolü (haber site haritası + bir bölüm). |

## Kurulum

Python 3.10+ gerekir. Paket PyPI'da yayımlanır (yayıncı kurulumu bekleniyor — aşağıya bakın); yayına girince:

```bash
uvx sabah-mcp
```

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "sabah": {
      "command": "uvx",
      "args": ["sabah-mcp"]
    }
  }
}
```

Giriş yok, API anahtarı yok. Salt okunur: sunucu yalnızca herkese açık sayfaları çeker.

## Yapay zekâ ajanları için

- Arama Türkçedir: Türkçe anahtar kelimeler kullanın (`emekli`, `altın`). Arama, Google Haberler site haritasındaki güncel öğeleri (yaklaşık son 2 gün) tarar — daha eski haberler aranamaz, çünkü sitenin kendi `/arama/` sayfası robots.txt'de engelli ve boş bir kabuk döndürür.
- Haber URL'leri iki biçimdedir — `/{bölüm}/{slug}-{id}` ve `/{bölüm}/YYYY/AA/GG/{slug}` — `sabah_get_article` için listelerden aldığınız tam URL'yi verin.
- Sitenin `wordCount` alanı, haber metninin kelime sayısıdır (basit bir bölmeyle bir-iki kelime farkla doğrulandı).
- Galeri tanıtımları (`/trend/galeri/...`) ve merkez (hub) bağlantılar listelerden çıkarılır. Video (`/video/`) ve yazarlar (`/yazarlar/`) kapsanmaz.
- Her yanıt `fetched_at` (UTC) ve `source` içerir.

## Nasıl çalışır

- Son haberler ve arama, Google Haberler site haritasından gelir (`/sitemap/news.xml`, başlık ve yayın tarihli 775 öğe). Site haritası düz isteklere HTTP 403 döndürür, bu yüzden tüm aktarım Chrome TLS kimlik taklidi (curl-cffi) kullanır.
- Son dakika haberleri `/son-dakika-haberleri/` sayfasından gelir (saat, tarih, kategori ve başlık bağlantısı içeren `.galleryItem` blokları).
- Bölüm listeleri, sunucuda oluşturulan bölüm sayfalarından gelir (`/{bölüm}/` — haber bağlantıları tam başlığı `title` özniteliğinde taşır).
- Haberler `NewsArticle` JSON-LD bloğundan gelir (başlık, yazar, tarihler, açıklama, `articleBody`, `wordCount`, görsel, anahtar kelimeler).
- İstekler ~0,8 sn arayla yapılır ve 403/429 durumunda başka bir parmak iziyle bir kez yeniden denenir.

## Sınırlamalar

- Haber site haritası yaklaşık son 2 günü kapsar — `sabah_search_news` daha eski haberleri bulamaz.
- `/turkiye/` ve `/politika/` sitede 404 döndürür; bölüm değildirler.
- Haberler hızlı değişir: son dakika öğesinin saati Türkiye saatidir (UTC+3), gösterilen yayın tarihine aittir.

## Lisans

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kişisel ve ticari olmayan kullanım için ücretsizdir; ticari kullanım için ayrı bir lisans gerekir.

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
