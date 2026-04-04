import { motion } from 'motion/react';
import { PageWrapper } from '@/components/layout/PageWrapper';
import { SEO } from '@/components/SEO';
import { faqs } from '@/data/resume';

export default function FAQ() {
  const faqSchema = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    "mainEntity": faqs.flatMap(category => 
      category.questions.map(q => ({
        "@type": "Question",
        "name": q.q,
        "acceptedAnswer": {
          "@type": "Answer",
          "text": q.a
        }
      }))
    )
  };

  return (
    <PageWrapper>
      <SEO title="FAQ" description="Frequently asked questions about IT infrastructure, automation, AI, and consulting services." schema={faqSchema} />
      <div className="container mx-auto px-6 md:px-12 max-w-4xl">
        <header className="mb-16 text-center">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tighter mb-4">Frequently Asked Questions</h1>
          <p className="text-xl text-muted-foreground">Answers to common questions about services, technology, and strategy.</p>
        </header>

        <div className="space-y-16">
          {faqs.map((category, index) => (
            <motion.section
              key={category.category}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: index * 0.1 }}
            >
              <h2 className="text-2xl font-bold mb-8 pb-2 border-b border-border text-accent">{category.category}</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                {category.questions.map((item, i) => (
                  <div key={i} className="p-6 bg-muted/30 rounded-xl border border-border">
                    <h3 className="text-lg font-semibold mb-3 leading-tight">{item.q}</h3>
                    <p className="text-muted-foreground leading-relaxed">{item.a}</p>
                  </div>
                ))}
              </div>
            </motion.section>
          ))}
        </div>
      </div>
    </PageWrapper>
  );
}
