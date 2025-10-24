# 🧠 Helium Market Intelligence & USP Forecast System

## ייעוד המערכת

מערכת AI מתקדמת לזיהוי **וריאציות ומוצרים עם פוטנציאל רווחי מקסימלי ב-Amazon FBA** תוך:
- ✅ בדיקת ריאליות מול נתוני שוק אמיתיים
- 🎯 זיהוי הזדמנויות עם ייחוד אמיתי (USP)
- 📊 תחזית מפורטת ל-36 חודשים
- 🤖 השלמת נתונים חסרים דרך AI

## תכונות מרכזיות

### 1. ניתוח שוק תחרותי מקיף
- מיפוי מתחרים לקלסטרים (פרימיום, בינוני, זול, חדש)
- חישוב מדדי שוק: P25/P50/P75/P90 לכל משתנה
- ניתוח ריכוזיות שוק (HHI Index)

### 2. Realism Model + Auto-Tuner
- בדיקת תחזיות מול 4 קריטריונים:
  - התאמה לשוק (40%)
  - קצב צמיחה הגיוני (30%)
  - רווחיות עקבית (20%)
  - סבירות ביקורות (10%)
- תיקון אוטומטי של תחזיות עד 5 איטרציות

### 3. AI Research Mode
- השלמת נתונים חסרים דרך OpenAI/Claude APIs
- אומדן COGS, ACOS, תקציב PPC ריאלי
- זיהוי פוטנציאל IP/פטנט

### 4. USP Generator
- זיהוי פורמולות ייחודיות מבוססות ניתוח מתחרים
- המלצות USP עם נימוק עסקי
- חישוב Novelty Score (0-1)

### 5. Ranking Engine
- דירוג משוקלל:
  - **45%** - ROI 36M
  - **25%** - Realism Score
  - **15%** - Investor Sexiness
  - **15%** - USP Novelty

### 6. ממשק Streamlit אינטראקטיבי
- העלאת CSV פשוטה
- גרפים אינטראקטיביים
- סימולטור "מה אם"
- הורדת תוצאות (CSV/ZIP)

## התקנה

### דרישות מקדימות
- Python 3.9+
- pip

### התקנת תלויות

```bash
pip install -r requirements.txt
```

### הגדרת API Keys (אופציונלי)

אם ברצונך להשתמש ב-AI Research Mode, הגדר משתני סביבה:

```bash
# OpenAI
export OPENAI_API_KEY="your-api-key-here"

# או Claude
export ANTHROPIC_API_KEY="your-api-key-here"
```

או הזן את המפתחות ישירות בממשק Streamlit.

## שימוש

### הפעלת המערכת

```bash
streamlit run streamlit_app.py
```

הדפדפן ייפתח אוטומטית ב-`http://localhost:8501`

### תהליך הניתוח

1. **העלה קובץ CSV עשיר** מ-Helium/Xray עם העמודות הבאות (לפחות חלקן):
   - `ASIN`, `Title`, `Brand`, `Price`, `Revenue`, `Units`
   - `BSR`, `Review Count`, `Rating`
   - `Active Sellers`, `Fees` (אופציונלי)

2. **הגדר פרמטרים** בסיידבר:
   - בחר ספק AI (OpenAI/Claude)
   - הזן API Key (אם נדרש)
   - קבע ציון ריאליות מטרה (ברירת מחדל: 75)
   - קבע ציון "סקסיות" מינימלי (ברירת מחדל: 70)

3. **לחץ על "הפק תחזית 36 חודשים ריאלית"**

4. **צפה בתוצאות:**
   - טבלת דירוג Top N מוצרים
   - פירוט USP לכל מוצר
   - גרפים: Revenue, Profit, ROI, Units, Reviews
   - השוואה ויזואלית בין מוצרים

5. **הורד תוצאות:**
   - CSV עם דירוג מלא
   - ZIP עם כל תחזיות ה-36 חודשים

6. **סימולטור "מה אם":**
   - שנה מחיר וראה השפעה על רווח

## מבנה הפרויקט

```
auto-video-transcriber/
├── streamlit_app.py              # ממשק Streamlit ראשי
├── requirements.txt              # תלויות
├── README.md                     # מסמך זה
├── src/                          # מודולי הליבה
│   ├── __init__.py
│   ├── utils.py                 # פונקציות עזר
│   ├── data_loader.py           # טעינת CSV
│   ├── market_analyzer.py       # ניתוח שוק תחרותי
│   ├── realism_checker.py       # Realism Model + Auto-Tuner
│   ├── forecast_generator.py    # תחזית 36 חודשים
│   ├── ai_research.py           # השלמת נתונים דרך LLM
│   ├── usp_generator.py         # מציאת פורמולות ייחודיות
│   └── ranking_engine.py        # דירוג סופי
├── config/                       # קונפיגורציה
│   └── __init__.py
└── data/                         # דוגמאות נתונים
    └── samples/
```

## פורמט קובץ CSV

### עמודות נדרשות (מינימום):
- `ASIN` - מזהה מוצר Amazon
- `Title` - כותרת המוצר
- `Price` - מחיר
- `Revenue` - הכנסות חודשיות
- `Units` - יחידות שנמכרו

### עמודות מומלצות:
- `Brand` - מותג
- `BSR` - Best Seller Rank
- `Review Count` - מספר ביקורות
- `Rating` - דירוג ממוצע
- `Active Sellers` - מספר מוכרים פעילים
- `Fees` - עמלות Amazon

### דוגמה:

```csv
ASIN,Title,Brand,Price,Revenue,Units,BSR,Review Count,Rating
B08ABC1234,Premium Magnesium Complex 500mg,HealthBrand,29.99,89970,3000,1250,1834,4.6
B08DEF5678,Organic Sleep Support Formula,NatureCo,24.95,74850,3000,2341,892,4.5
```

## דוגמת פלט

### טבלת דירוג:
| Rank | ASIN | Title | Total Score | ROI 36M | Realism | Investor | USP Novelty |
|------|------|-------|-------------|---------|---------|----------|-------------|
| 1 | B08ABC1234 | Premium Magnesium Complex... | 87.3 | 156% | 82.1 | 75.0 | 0.68 |
| 2 | B08DEF5678 | Organic Sleep Support... | 83.5 | 142% | 79.3 | 72.0 | 0.61 |

### תחזית 36 חודשים (דוגמה):
```csv
month,price,units,revenue,profit_total,roi_cumulative,reviews_cum
2024-01-01,29.99,30,899.7,245.3,12.5,1
2024-02-01,29.99,45,1349.55,412.8,24.1,2
2024-03-01,29.99,60,1799.4,598.2,35.3,4
...
```

## Troubleshooting

### שגיאה: "No module named 'src'"
וודא שאתה מריץ מתוך התיקייה הראשית של הפרויקט.

### AI Research לא עובד
- וודא שהזנת API Key תקין
- בדוק משתני סביבה: `echo $OPENAI_API_KEY`
- המערכת תמשיך לעבוד עם ערכי ברירת מחדל גם ללא AI

### ביצועים איטיים
- המערכת מעבדת עד 20 מוצרים בו-זמנית (ברירת מחדל)
- AI calls יכולים להאט - שקול להפעיל ללא AI למערכי נתונים גדולים

## License

MIT License - ראה LICENSE לפרטים.

## תמיכה

לשאלות ובעיות, פתח Issue ב-GitHub repository.

---

**מערכת זו פותחה לסייע בזיהוי הזדמנויות עסקיות מבוססות נתונים.**
**תמיד בצע due diligence נוספת לפני השקעה.**
