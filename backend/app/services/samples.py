"""Realistic Turkish and English sample meeting transcripts for one-click exploration."""

SAMPLES: list[dict] = [
    {
        "id": "sprint-planning-tr",
        "title": "Q1 Ürün Lansmanı & Sprint Planlama Toplantısı",
        "language": "tr",
        "description": "Kararlar, riskler, kritik öncelikler, sorumlu kişiler ve teslim tarihleri içeren Türkçe sprint toplantı notu.",
        "raw_notes": (
            "Q1 Ürün Lansmanı & Sprint Planlama Toplantısı\n\n"
            "Nurhak: Arkadaşlar merhaba, bugünkü toplantıda lansman öncesi son sprint görevlerini netleştireceğiz.\n"
            "Karar: Beta sürümü PostgreSQL 16 altyapısıyla 15 Ocak tarihinde yayına alınacak.\n"
            "Karar: İlk aşamada sadece kurumsal müşterilere kapalı pilot erişim verilecek.\n"
            "Ayşe: API hız sınırlaması ve kimlik doğrulama testleri acil tamamlanmalı. "
            "@Ayşe Cuma gününe kadar güvenlik taraması raporunu ve JWT yenileme testlerini bitirecek.\n"
            "Kerem: @Kerem Pazartesi gününe kadar React kontrol panelindeki mobil responsive hatalarını düzeltmeli.\n"
            "Zeynep: Müşteri veri göçü sırasında eski CSV dosyalarında karakter kodlama riski bulunuyor. "
            "Bu gecikme lansman tarihini etkileyebilir.\n"
            "Risk: Ödeme sağlayıcısının test ortamında yaşanan kesinti entegrasyon testlerini bloke ediyor.\n"
            "Nurhak: TODO @Nurhak 2027-01-08 tarihine kadar otomatik yedekleme ve izleme scriptini hazırlayacak.\n"
            "Ayşe: @Zeynep hafta sonuna kadar UTF-8 dönüştürme ve veri doğrulama kılavuzunu paylaşmalı.\n"
            "Kerem: İleride kullanıcı belgelerini güncellemek için kısa bir eğitim videosu çekebiliriz, düşük öncelik."
        ),
    },
    {
        "id": "crm-migration-en",
        "title": "Enterprise CRM Migration & API Integration Kickoff",
        "language": "en",
        "description": "Multi-speaker English kickoff transcript with architecture decisions, blockers, owners, and due dates.",
        "raw_notes": (
            "Enterprise CRM Migration & API Integration Kickoff\n\n"
            "Alex: Welcome team. Let's lock down the migration timeline and immediate owners.\n"
            "Decision: We will run a dual-write sync pipeline between the legacy CRM and PostgreSQL for two weeks before cutover.\n"
            "Decision: All webhook integrations must expose OpenAPI schemas with automated CI checks.\n"
            "Risk: Duplicate customer email records in the legacy export may break unique constraints during staging load.\n"
            "Blocker: Staging SSO credentials have not been provisioned by IT security yet, which blocks end-to-end testing.\n"
            "Action: @Priya will build the deduplication script and validation report by Friday. High priority.\n"
            "Action: @Nurhak will implement the REST webhook retry queue and dead-letter logging by 2027-01-12. Critical.\n"
            "David: @David needs to update the React admin monitoring table and add CSV export by Wednesday.\n"
            "Alex: @Alex will schedule the stakeholder sign-off review tomorrow afternoon.\n"
            "Priya: Low priority follow-up: draft the onboarding playbook for the support team next sprint."
        ),
    },
]


def get_sample_metadata() -> list[dict]:
    return [
        {
            "id": item["id"],
            "title": item["title"],
            "language": item["language"],
            "description": item["description"],
        }
        for item in SAMPLES
    ]


def get_sample_by_id(sample_id: str) -> dict | None:
    for item in SAMPLES:
        if item["id"] == sample_id:
            return item
    return None
