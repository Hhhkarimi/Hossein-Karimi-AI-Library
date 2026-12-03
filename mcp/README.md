<div dir="rtl">

# سرورهای MCP

این بخش شامل سرورهای قابل اجرای Model Context Protocol برای اتصال ابزارهای هوش مصنوعی به سرویس‌ها و منابع بیرونی است.

## سرورهای موجود

| پروژه | کاربرد | اتصال | راهنما |
|---|---|---|---|
| [Digikala MCP](./digikala-mcp/) | استخراج دیدگاه از لینک محصول یا دستهٔ فیلترشده، مقایسه و خروجی CSV و JSON | `stdio` | [نصب و استفاده](./digikala-mcp/README.md) |
| [Shopino MCP](./shopino-mcp/) | جست‌وجوی پوشاک، مقایسهٔ قیمت، فروش ویژه و ارزیابی افت تاریخی قیمت | `stdio` | [نصب و استفاده](./shopino-mcp/README.md) |
| [Torob MCP](./torob-mcp/) | جست‌وجوی کالا، قیمت و فروشندگان، مشاهدهٔ مشخصات و مقایسهٔ محصولات ترب با ۱۰ ابزار | `stdio` و `Streamable HTTP` | [نصب و استفاده](./torob-mcp/README.md) |
| [Scopus Profiles MCP](./scopus-mcp/) | ۲۷ ابزار؛ نام و دانشگاه به فایل Excel از نمای عمومی Scopus بدون کلید API | `stdio` و `Streamable HTTP` | [نصب و استفاده](./scopus-mcp/README.md) |
| [FutureTools MCP](./futuretools-mcp/) | ۱۵ ابزار برای دریافت زنده، جست‌وجو، مقایسه و Excel، بدون کلید API و سرویس پولی | `stdio` و `Streamable HTTP` | [نصب و استفاده](./futuretools-mcp/README.md) |


## Scopus Profiles MCP

کد رایگان با مجوز MIT است. ابزار Excel در حالت پیش‌فرض از نمای عمومی Scopus بدون کلید API استفاده می‌کند؛ طبق مستندات Elsevier، این نما معمولاً فقط ۱۰ مقالهٔ اول را نشان می‌دهد. خروجی ناقص صریح گزارش می‌شود. دریافت زنده از صفحات عمومی هنوز از محیط ساخت تأیید نشده است. ابزارهای API اختیاری به دسترسی مجاز Elsevier نیاز دارند. هیچ داده‌ای از پایگاه دیگر به نام Scopus جایگزین نمی‌شود.

[راهنما و ابزارها](./scopus-mcp/README.md) · [گزارش آزمون و مرزهای دسترسی](./scopus-mcp/docs/VERIFICATION.md)

## Torob MCP

پیاده‌سازی مستقل با TypeScript و SDK رسمی MCP است. نسخهٔ محلی به کلید API ترب نیاز ندارد؛ برای استقرار HTTP خارج از دستگاه، تنظیمات احراز هویت در راهنمای پروژه آمده است. ورودی و تنظیمات Cloudflare Workers نیز همراه آن است.

کد منبع، راهنمای فارسی، تنظیمات نمونهٔ اتصال، آزمون‌های خودکار و اسکریپت آزمون زنده در پوشهٔ پروژه قرار دارند. API ترب غیررسمی و مستندنشده است و ممکن است تغییر کند. این پروژه وابسته یا مورد تأیید ترب نیست.

## ساختار

```text
mcp/
├── README.md
├── scopus-mcp/
│   ├── README.md
│   ├── src/
│   ├── test/
│   └── docs/
└── torob-mcp/
    ├── README.md
    ├── package.json
    ├── src/
    ├── test/
    ├── scripts/
    ├── examples/
    └── docs/
```

مجوز هر پروژه در فایل `LICENSE` همان پروژه مشخص شده است.

</div>
