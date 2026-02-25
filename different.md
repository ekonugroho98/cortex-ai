# CortexAI vs n8n

## AI-Powered Data Investigation vs Workflow Automation

Dokumen ini menjelaskan perbedaan **CortexAI** dan **n8n** secara objektif, termasuk kapan masing-masing tool cocok digunakan, keterbatasannya, serta bagaimana keduanya dapat dikombinasikan.

> **TL;DR**
> n8n adalah tool yang sangat baik untuk *workflow automation*.
> CortexAI menyelesaikan *problem yang berbeda*: **AI-powered data query & investigation** yang aman dan siap produksi.

---

## Perbandingan Singkat

| Aspect                     | CortexAI (Project ini)                                      | n8n                                            |
| -------------------------- | ----------------------------------------------------------- | ---------------------------------------------- |
| **Fokus Utama**      | AI-powered Data Query & Investigation Agent                 | Workflow Automation Platform                   |
| **Target User**      | Management, Data Analyst, Software Engineer                 | Business User, Ops, Non-technical User         |
| **Primary Use Case** | Natural language → SQL / Elasticsearch query + AI analysis | Connect apps, automate tasks, scheduled jobs   |
| **Complexity**       | Lebih kompleks (code-level, API-driven)                     | Lebih mudah (no-code / low-code)               |
| **AI Integration**   | Deep, domain-aware AI (Claude Code CLI, schema-aware)       | Generic LLM node (manual prompting)            |
| **Query Generation** | ✅ Native NL → SQL / ES (safe & validated)                 | ⚠️ Possible via LLM node, but manual & risky |
| **Security**         | ✅ Built-in production security                             | ⚠️ Must be implemented manually              |
| **Flexibility**      | ✅ Full control (code & logic)                              | ⚠️ Limited by available nodes                |
| **UI / Interface**   | REST API (programmatic)                                     | Visual workflow builder                        |

---

## Hal yang Tidak Native / Tidak Ideal di n8n

> Catatan penting:
> n8n **bisa** melakukan beberapa hal di bawah secara teknis,
> **namun tidak dirancang khusus** untuk use case ini dan membutuhkan banyak custom engineering.

---

### 1. Natural Language → SQL / Elasticsearch (Production-grade)

**Contoh:**
User: "Show me top 10 users by revenue from last month"

markdown
Copy code

- **CortexAI**

  - Understand intent
  - Generate SQL sesuai schema
  - Validate query (SELECT-only)
  - Execute & return hasil
- **n8n**

  - ⚠️ Bisa menggunakan LLM node + custom prompt
  - ❌ Tidak schema-aware
  - ❌ Tidak ada query validation
  - ❌ Berisiko SQL injection / destructive query

➡️ **Masalahnya bukan “tidak bisa”, tapi “tidak aman & tidak reliable”**

---

### 2. Intelligent Data Source Routing

**Contoh:**
User: "Find all errors in production"

markdown
Copy code

- **CortexAI**

  - AI memahami konteks “error / production”
  - Auto-route ke Elasticsearch (logs)
  - Tidak perlu user tahu data source
- **n8n**

  - ❌ Routing harus ditentukan manual (if/else)
  - ❌ Tidak ada reasoning layer untuk auto-decide data source

---

### 3. Production-grade Data Security (Out-of-the-box)

**CortexAI (Built-in):**

- ✅ PII detection & masking
- ✅ Query allowlist (SELECT-only)
- ✅ Audit logging
- ✅ Cost tracking & usage limits
- ✅ Data access policy

**n8n:**

- ⚠️ Semua fitur di atas harus:
  - Custom JavaScript
  - External service
  - Manual governance

---

### 4. AI-powered Analysis & Answer Summarization

**Contoh:**
User: "Cek order ID 12345 sudah push ke HO belum?"

markdown
Copy code

- **CortexAI**

  - Search logs & database
  - Analyze results
  - Return clear answer:
    > "YA — order sudah push ke HO dengan status 200"
    >
- **n8n**

  - ⚠️ Bisa return data mentah
  - ⚠️ Bisa kirim data ke LLM untuk summary
  - ❌ Tidak stateful
  - ❌ Tidak context-aware
  - ❌ Tidak reliable untuk investigasi kompleks

---

## Hal yang JAUH Lebih Mudah di n8n

### 1. Workflow Automation

- Drag & drop nodes
- Connect → run → done
- Sangat cepat untuk automation sederhana

### 2. App Integration

- 400+ built-in integrations
- Slack, Gmail, Notion, Google Sheets, dll

### 3. Visual Builder

- Mudah dipahami oleh user non-teknikal
- Sangat cocok untuk ops & business flow

---

## Kenapa Project Ini Tidak Menggunakan n8n Saja?

### Use Case CortexAI:

**Enterprise Data Investigation Platform**

Dirancang khusus untuk:

### 1. Data Analyst

- Query BigQuery / Elasticsearch dengan natural language
- Tidak perlu menulis SQL / ES DSL
- Mendapatkan **jawaban**, bukan raw data

### 2. Backend Engineer

- REST API untuk data query
- Full control atas logic & security
- Production-grade governance

### 3. Support / Ops Team

- Investigasi order / issue dengan cepat
- Tidak perlu belajar Elasticsearch
- Output berupa kesimpulan:
  > “YA / TIDAK + alasan”
  >

---

## Contoh Use Case yang Berbeda

### Scenario 1:

**"Email me daily revenue report"**

- **n8n** ✅ Perfect fit

  - Cron trigger
  - BigQuery node
  - Email node
  - Done dalam hitungan menit
- **CortexAI** ❌ Overkill

  - Tidak fokus ke automation
  - Tidak punya email integration

---

### Scenario 2:

**"Cek order 12345 ada masalah apa?"**

- **n8n**

  - ⚠️ Harus manual define query
  - ⚠️ Return raw JSON
  - ⚠️ User harus interpret sendiri
- **CortexAI** ✅ Perfect fit

  - Natural language input
  - Auto-search logs & data
  - AI analysis → clear explanation

---

## Kesimpulan

### Gunakan n8n jika:

- ✅ Fokus pada workflow automation
- ✅ User non-teknikal
- ✅ Butuh visual builder
- ✅ Integrasi aplikasi cepat

### Gunakan CortexAI jika:

- ✅ Natural language → SQL / ES
- ✅ AI analysis & summarization
- ✅ Production-grade security
- ✅ REST API integration
- ✅ Investigasi data & log tanpa SQL/ES knowledge

---

## Bisa Dikombinasikan?

### YA — dan ini justru ideal

**Contoh Arsitektur:**

1. User kirim pesan di Slack
2. n8n menerima trigger
3. n8n call CortexAI API
4. CortexAI analyze & return answer
5. n8n post hasil ke Slack

➡️ **Best of both worlds**
n8n = orchestration & UX
CortexAI = intelligence & reasoning

---

## Penutup

n8n adalah tool yang sangat powerful untuk automation umum.CortexAI hadir untuk menyelesaikan **problem yang berbeda**:

> **AI-powered data query & investigation yang aman, terkontrol, dan siap produksi.**
