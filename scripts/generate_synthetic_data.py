"""Generate synthetic PG rent data with Faker and optional Groq LLM notes."""
import argparse, json, os, random
from pathlib import Path
from datetime import date
from dotenv import load_dotenv
from faker import Faker

load_dotenv()
fake = Faker("en_IN")

def llm_note(name, area, city):
    """LLM creates only a fictional descriptive note, never financial facts."""
    key = os.getenv("GROQ_API_KEY")
    if not key:
        return f"Fictional tenant profile in {area}, {city}."
    try:
        from groq import Groq
        client = Groq(api_key=key)
        response = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=0.3, max_tokens=60,
            messages=[
                {"role":"system","content":"Write one short neutral fictional tenant communication-context sentence. Do not invent payment facts, money, contact details, or sensitive personal traits."},
                {"role":"user","content":f"Fictional tenant {name}, locality {area}, city {city}. Write a neutral context note."}
            ])
        return response.choices[0].message.content.strip()
    except Exception:
        return f"Fictional tenant profile in {area}, {city}."

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tenants", type=int, default=60)
    parser.add_argument("--months", type=int, default=2)
    parser.add_argument("--output", default="data/rent_demo.json")
    args = parser.parse_args()
    random.seed(20261221); Faker.seed(20261221)
    areas = ["Kukatpally","Madhapur","Miyapur","Ameerpet","Gachibowli","Kondapur","Begumpet","HITEC City"]
    cities = ["Hyderabad","Hyderabad","Secunderabad","Vijayawada","Guntur"]
    properties, tenants, rent_records, payments = [], [], [], []
    for i in range(1,7):
        area=random.choice(areas); city=random.choice(cities)
        properties.append({"property_id":f"PG{i:03d}","property_name":fake.company()+" PG",
            "address":f"{fake.building_number()}, {area} Main Road","area":area,"city":city,
            "room_capacity":random.choice([20,24,30,36,40])})
    months=["2026-11","2026-12"][:max(1,min(args.months,2))]
    for i in range(1,args.tenants+1):
        prop=random.choice(properties); name=fake.name()
        tenant={"tenant_id":f"TEN{i:04d}","name":name,
            "phone":"+91-9"+str(random.randint(100000000,999999999)),
            "email":f"tenant{i:04d}@example.test","city":prop["city"],
            "property_id":prop["property_id"],"room_number":f"{random.choice(['A','B','C'])}-{random.randint(101,520)}",
            "communication_context":llm_note(name,prop["area"],prop["city"])}
        tenants.append(tenant)
        for month in months:
            rent_id=f"RENT{len(rent_records)+1:05d}"; amount=random.choice([6500,7000,7500,8000,8500,9000,10000,11000])
            status=random.choices(["paid","unpaid","pending","partial"],[55,18,15,12])[0]
            rent_records.append({"rent_id":rent_id,"tenant_id":tenant["tenant_id"],"property_id":prop["property_id"],
                "billing_month":month,"monthly_rent_inr":amount,"due_date":f"{month}-{random.choice([1,3,5,7,10]):02d}",
                "payment_status":status,"late_fee_per_day_inr":100,"grace_days":3})
            paid=amount if status=="paid" else (random.randint(1000,amount-500) if status=="partial" else 0)
            if paid:
                payments.append({"payment_id":f"PAY{len(payments)+1:05d}","rent_id":rent_id,"amount_paid_inr":paid,
                    "payment_date":f"{month}-{random.randint(1,25):02d}","payment_method":random.choice(["UPI","Bank Transfer","Cash","Card"]),
                    "verification_status":"verified" if status in ["paid","partial"] else "pending",
                    "reference":f"SYNTH-{random.randint(100000,999999)}"})
    output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps({"metadata":{"dataset_name":"PG-03 Synthetic Rent Collection Dataset",
        "generated_on":date.today().isoformat(),"currency":"INR","synthetic_only":True,"faker_locale":"en_IN"},
        "properties":properties,"tenants":tenants,"rent_records":rent_records,"payments":payments},indent=2,ensure_ascii=False),encoding="utf-8")
    print(f"Generated {len(tenants)} tenants, {len(properties)} properties, {len(rent_records)} rent records, {len(payments)} payment records in {output}")

if __name__=="__main__": main()
