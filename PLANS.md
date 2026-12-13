# Плани на майбутнє: компанії для відстеження (Java / Kotlin / Spring, Прага)

Список компаній-кандидатів для додавання до [config/sites.yaml](config/sites.yaml).

## 1. Банки та фінтех у Празі
- [x] **Barclays** (Prague Technology Centre) — Technology Developer Graduate Programme, Java / мікросервіси
  - ✅ **Додано в `config/sites.yaml` (`workday`, `id: barclays`)**: фільтр по локаціях у Празі (`Gemini Building A/B, Prague`)
- [x] **Česká spořitelna / Erste Digital** — платформа George, Java / Spring Boot / Kotlin / Kafka
  - ✅ **Додано в `config/sites.yaml` (`almacareer`, `id: csas`)**: `https://csas.jobs.cz/?location=R200000`
- [x] **ČSOB** — IT-відділ у Празі (Radlice), Java / Kotlin / Spring Boot
  - ✅ **Додано в `config/sites.yaml` (`almacareer`, `id: csob`)**: `https://csob.jobs.cz/?location=R200000`
- [x] **Raiffeisenbank / Raiffeisen Tech** — Java / Spring Boot / Kotlin
  - ✅ **Додано в `config/sites.yaml` (`almacareer`, `id: rb`)**: `https://rb.jobs.cz/?location=R200000` (оновлено `almacareer.py` для підтримки `<meta http-equiv="refresh">` та вибору локального `script.min.js`)
- [ ] **Air Bank** — Java / Spring Boot
  - ❌ **Інша платформа**: `https://airbank.jobs.cz` повертає 404, а `https://kariera.airbank.cz` не використовує `almacareer` (`script.min.js` не знайдено)
- [x] **MONETA Money Bank** — Java / Spring Boot
  - ✅ **Додано в `config/sites.yaml` (`almacareer`, `id: moneta`)**: `https://moneta.jobs.cz/?location=R200000`

## 2. Продуктові IT-компанії та R&D-хаби
- [x] **Ataccama** — Data Management / AI, Java / Spring Boot
  - ✅ **Додано в `config/sites.yaml` (`generic_html`, `id: ataccama`)**: `https://jobs.ataccama.com/?limit=100` (фільтр Праги)
- [x] **Rohlik Group** — e-commerce / логістика, Java / Spring Boot
  - ✅ **Додано в `config/sites.yaml` (`generic_html`, `id: rohlik`)**: `https://career.rohlik.group/cz/jobs/` (фільтр Праги)
- [x] **Pure Storage** — R&D у Празі, хмарні та management-сервіси на Java / Spring Boot
  - ✅ **Додано в `config/sites.yaml` (`greenhouse`, `id: pure_storage`)**: новий скрапер `greenhouse` (`boards-api.greenhouse.io`, фільтр Праги)
- [ ] **Oracle** — празький офіс, Java / Spring, стажування
- [ ] **SAP** — празький офіс, Java / Spring, студентські програми
  - ❌ **Блокується (HTTP 403)**: `https://jobs.sap.com/search/?locationsearch=Prague` повертає 403
- [x] **Škoda Auto** — Škoda X / Digital, Java / Spring Boot, *Stáže pro studenty*
  - ✅ **Додано в `config/sites.yaml` (`generic_html`, `id: skoda`)**: `https://www.skoda-kariera.cz/`
- [ ] **Red Hat** — Java / OpenJDK / Quarkus, студентські стажування
  - ❌ **Блокується (HTTP 429)**: `https://redhat.wd5.myworkdayjobs.com/Jobs` повертає 429 Too Many Requests
- [ ] **Gen (Avast)** — празька штаб-квартира, студентські/junior бекенд ролі
  - ❌ **Блокується (HTTP 429)**: `https://gen.wd1.myworkdayjobs.com/careers` повертає 429 Too Many Requests

## 3. Консалтинг, аутсорсинг та Junior / Part-time дружні компанії
- [ ] **Profinit** — сильний Java-напрямок, беруть студентів і джунів
  - ⏸️ **Відкладено**: наймають через `jobs.amdocs.com/careers`, наразі 0 вакансій у Празі
- [x] **DHL IT Services** — великий IT-хаб у Празі (Chodov), Java-команди
  - ✅ **Додано в `config/sites.yaml` (`almacareer`, `id: dhl`)**: `https://dhl.jobs.cz/?location=R200000` (оновлено `almacareer.py` для підтримки локалізованого ключа `main-cs`)
- [ ] **AspectWorks** — Junior Java / студентські позиції
  - ❌ **Прострочений SSL-сертифікат** на `aspectworks.com`
- [x] **SEFIRA** — Junior Java / enterprise-рішення
  - ✅ **Додано в `config/sites.yaml` (`generic_html`, `id: sefira`)**: `https://www.sefira.com/kariera-prehled-volnych-pozic/`
- [ ] **Deloitte** — альтернатива PwC у консалтингу
- [ ] **Accenture** — альтернатива PwC у консалтингу
  - ❌ **Блокується (HTTP 429)**: `https://accenture.wd103.myworkdayjobs.com/AccentureCareers` повертає 429 Too Many Requests
- [x] **EY** — альтернатива PwC у консалтингу
  - ✅ **Додано в `config/sites.yaml` (`generic_html`, `id: ey`)**: `https://careers.ey.com/ey/search/?locationsearch=Prague`

## 4. Агрегатори (для ручного або окремого моніторингу)
- [x] **Junior.guru** — спеціалізований портал для джунів і стажерів у Чехії
  - ✅ **Додано в `config/sites.yaml` (`generic_html`, `id: junior_guru`)**: `https://junior.guru/jobs/`
- [ ] **StartupJobs.cz** — стартапи та менші продуктові компанії в Празі
