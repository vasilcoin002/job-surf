# Плани на майбутнє: компанії для відстеження (Java / Kotlin / Spring, Прага)

Список компаній-кандидатів для додавання до [config/sites.yaml](config/sites.yaml).

## 1. Банки та фінтех у Празі
- [x] **Barclays** (Prague Technology Centre) — Technology Developer Graduate Programme, Java / мікросервіси
  - ✅ **Додано в `config/sites.yaml` (`workday`, `id: barclays`)**: фільтр по локаціях у Празі (`Gemini Building A/B, Prague`)
- [x] **Česká spořitelna / Erste Digital** — платформа George, Java / Spring Boot / Kotlin / Kafka
  - ✅ **Додано в `config/sites.yaml` (`almacareer`, `id: csas`)**: `https://csas.jobs.cz/?location=R200000`
- [x] **ČSOB** — IT-відділ у Празі (Radlice), Java / Kotlin / Spring Boot
  - ✅ **Додано в `config/sites.yaml` (`almacareer`, `id: csob`)**: `https://csob.jobs.cz/?location=R200000`
- [ ] **Raiffeisenbank / Raiffeisen Tech** — Java / Spring Boot / Kotlin
  - ⚠️ **Потребує доопрацювання (`almacareer`)**: `https://rb.jobs.cz` використовує Alma Career (`script.min.js`), але скрапер падає з `Could not locate main widget config in Alma Career script.min.js`
- [ ] **Air Bank** — Java / Spring Boot
  - ❌ **Інша платформа**: `https://airbank.jobs.cz` повертає 404, а `https://kariera.airbank.cz` не використовує `almacareer` (`script.min.js` не знайдено)
- [x] **MONETA Money Bank** — Java / Spring Boot
  - ✅ **Додано в `config/sites.yaml` (`almacareer`, `id: moneta`)**: `https://moneta.jobs.cz/?location=R200000`

## 2. Продуктові IT-компанії та R&D-хаби
- [ ] **Ataccama** — Data Management / AI, Java / Spring Boot
- [ ] **Rohlik Group** — e-commerce / логістика, Java / Spring Boot
- [ ] **Pure Storage** — R&D у Празі, хмарні та management-сервіси на Java / Spring Boot
- [ ] **Oracle** — празький офіс, Java / Spring, стажування
- [ ] **SAP** — празький офіс, Java / Spring, студентські програми

## 3. Консалтинг, аутсорсинг та Junior / Part-time дружні компанії
- [ ] **Profinit** — сильний Java-напрямок, беруть студентів і джунів
- [ ] **DHL IT Services** — великий IT-хаб у Празі (Chodov), Java-команди
  - ⚠️ **Потребує доопрацювання (`almacareer`)**: `https://dhl.jobs.cz` використовує Alma Career (`script.min.js`), але падає з `Could not locate main widget config in Alma Career script.min.js`
- [ ] **AspectWorks** — Junior Java / студентські позиції
- [ ] **SEFIRA** — Junior Java / enterprise-рішення
- [ ] **Deloitte** — альтернатива PwC у консалтингу
- [ ] **Accenture** — альтернатива PwC у консалтингу
  - ❌ **Блокується (HTTP 429)**: `https://accenture.wd103.myworkdayjobs.com/AccentureCareers` повертає 429 Too Many Requests
- [ ] **EY** — альтернатива PwC у консалтингу

## 4. Агрегатори (для ручного або окремого моніторингу)
- [ ] **Junior.guru** — спеціалізований портал для джунів і стажерів у Чехії
- [ ] **StartupJobs.cz** — стартапи та менші продуктові компанії в Празі
