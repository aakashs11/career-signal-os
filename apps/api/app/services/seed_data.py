from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class SeedCompany:
    name: str
    hq_location: str
    india_office_location: str
    stage: str
    funding_usd_millions: float
    employee_band: str
    one_liner: str
    source_url: str


SEED_COMPANIES: tuple[SeedCompany, ...] = (
    SeedCompany("Sarvam AI", "Bengaluru", "Bangalore", "series_b", 53.0, "100-500", "Indian foundation models for enterprises", "https://sarvam.ai"),
    SeedCompany("Krutrim", "Bengaluru", "Bangalore", "series_a", 74.0, "100-500", "AI platform and models for Indian languages", "https://www.olakrutrim.com"),
    SeedCompany("Yellow.ai", "Bengaluru", "Bangalore", "series_c", 102.0, "500-1000", "Conversational AI for enterprise support and sales", "https://yellow.ai"),
    SeedCompany("Observe.AI", "San Francisco", "Bangalore", "series_c", 214.0, "500-1000", "Contact center intelligence with GenAI", "https://www.observe.ai"),
    SeedCompany("Glean", "Palo Alto", "Bangalore", "series_e", 560.0, "500-1000", "Enterprise search and AI assistants", "https://www.glean.com"),
    SeedCompany("Postman", "San Francisco", "Bangalore", "private", 430.0, "1000+", "API collaboration and AI-assisted API tooling", "https://www.postman.com"),
    SeedCompany("Freshworks", "San Mateo", "Chennai/Bangalore", "public", 1484.0, "5000+", "SaaS with AI copilots for CX and IT", "https://www.freshworks.com"),
    SeedCompany("Razorpay", "Bengaluru", "Bangalore", "series_f", 741.0, "1000+", "Fintech platform with AI-led risk and support tooling", "https://razorpay.com"),
    SeedCompany("BrowserStack", "Dublin", "Mumbai", "series_b", 252.0, "1000+", "Cloud testing platform with AI-powered quality workflows", "https://www.browserstack.com"),
    SeedCompany("Darwinbox", "Hyderabad", "Bangalore", "series_d", 270.0, "500-1000", "HR platform with AI workflow automation", "https://darwinbox.com"),
    SeedCompany("Whatfix", "San Jose", "Bangalore", "series_e", 265.0, "1000+", "Digital adoption and in-app guidance with AI", "https://whatfix.com"),
    SeedCompany("Lentra", "Pune", "Bangalore", "series_b", 60.0, "500-1000", "Lending cloud with AI underwriting workflows", "https://www.lentra.ai"),
    SeedCompany("LeadSquared", "Bengaluru", "Bangalore", "series_b", 153.0, "1000+", "Sales execution platform with AI assistants", "https://www.leadsquared.com"),
    SeedCompany("Uniphore", "Palo Alto", "Bangalore", "series_e", 620.0, "1000+", "AI-native customer experience automation", "https://www.uniphore.com"),
    SeedCompany("Mindtickle", "San Francisco", "Bangalore", "series_e", 281.0, "1000+", "Revenue enablement with AI coaching", "https://www.mindtickle.com"),
    SeedCompany("Perfios", "Bengaluru", "Bangalore", "series_d", 460.0, "1000+", "B2B fintech data intelligence with AI automation", "https://www.perfios.com"),
    SeedCompany("Chargebee", "San Francisco", "Bangalore", "series_h", 470.0, "1000+", "Subscription billing with AI-led retention insights", "https://www.chargebee.com"),
    SeedCompany("CleverTap", "Mumbai", "Mumbai", "series_d", 185.0, "500-1000", "Retention cloud with AI personalization", "https://clevertap.com"),
    SeedCompany("MoEngage", "San Francisco", "Bangalore", "series_e", 210.0, "500-1000", "Customer engagement suite with AI orchestration", "https://www.moengage.com"),
    SeedCompany("InVideo", "Singapore", "Bangalore", "series_b", 55.0, "100-500", "AI video creation for teams and creators", "https://invideo.io"),
    SeedCompany("Simpl", "Bengaluru", "Bangalore", "series_b", 83.0, "100-500", "Checkout and payments with risk intelligence", "https://getsimpl.com"),
    SeedCompany("Plum", "Bengaluru", "Bangalore", "series_c", 175.0, "500-1000", "Insurance platform with AI-assisted operations", "https://www.plumhq.com"),
    SeedCompany("Pocket FM", "Bengaluru", "Bangalore", "series_d", 196.0, "500-1000", "Audio storytelling platform using GenAI tooling", "https://pocketfm.com"),
    SeedCompany("Scapia", "Bengaluru", "Bangalore", "series_b", 40.0, "100-500", "Travel fintech with AI-first customer journey", "https://www.scapia.cards"),
    SeedCompany("Lokal", "Bengaluru", "Bangalore", "series_b", 45.0, "100-500", "Regional content platform using recommendation AI", "https://lokalapp.com"),
    SeedCompany("Rephrase.ai", "Bengaluru", "Bangalore", "series_a", 16.0, "20-100", "Synthetic video generation for enterprise campaigns", "https://www.rephrase.ai"),
    SeedCompany("Aisensy", "Bengaluru", "Bangalore", "series_a", 8.0, "20-100", "WhatsApp engagement platform with AI copilots", "https://aisensy.com"),
    SeedCompany("Fi Money", "Bengaluru", "Bangalore", "series_c", 147.0, "500-1000", "Consumer fintech app with AI money insights", "https://fi.money"),
    SeedCompany("IDfy", "Mumbai", "Mumbai", "series_d", 94.0, "500-1000", "Identity and risk verification platform", "https://www.idfy.com"),
    SeedCompany("Locus", "Bengaluru", "Bangalore", "series_c", 138.0, "500-1000", "Logistics automation with AI optimization", "https://locus.sh"),
)


ROLE_TEMPLATES = (
    {
        "title": "Senior Applied AI Engineer",
        "seniority_level": "senior",
        "required_skills": ["Python", "FastAPI", "RAG", "LLM evaluation", "Vector stores"],
        "nice_to_have_skills": ["Promptfoo", "LangChain", "Docker", "GCP"],
        "responsibilities": [
            "Build and ship user-facing AI features",
            "Design retrieval and evaluation workflows",
            "Own reliability and quality metrics for LLM systems",
        ],
    },
    {
        "title": "LLM Platform Engineer",
        "seniority_level": "mid-senior",
        "required_skills": ["Python", "Agent orchestration", "Prompt engineering", "CI/CD"],
        "nice_to_have_skills": ["LlamaIndex", "pgvector", "AWS", "Databricks"],
        "responsibilities": [
            "Build reusable AI platform components",
            "Integrate model and vector infrastructure",
            "Improve latency and quality for production workloads",
        ],
    },
)


def iter_seed_companies() -> Iterable[SeedCompany]:
    return SEED_COMPANIES
