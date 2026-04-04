import { motion } from 'motion/react';
import { PageWrapper } from '@/components/layout/PageWrapper';
import { SEO } from '@/components/SEO';
import { blogs, personalInfo } from '@/data/resume';
import { ArrowRight, BookOpen } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function Insights() {
  const blogSchema = {
    "@context": "https://schema.org",
    "@type": "Blog",
    "blogPost": blogs.map(b => ({
      "@type": "BlogPosting",
      "headline": b.title,
      "description": b.summary,
      "author": {
        "@type": "Person",
        "name": personalInfo.name
      },
      "datePublished": b.date
    }))
  };

  return (
    <PageWrapper>
      <SEO title="Blog & Insights" description="Articles and insights on IT infrastructure, High Availability, AI integration, and virtualization." schema={blogSchema} />
      <div className="container mx-auto px-6 md:px-12 max-w-5xl">
        <header className="mb-16">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tighter mb-4">Blog & Insights</h1>
          <p className="text-xl text-muted-foreground">Thoughts on infrastructure modernization, AI, and enterprise IT.</p>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {blogs.map((blog, index) => (
            <motion.article
              key={blog.id}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: index * 0.1 }}
              className="group flex flex-col p-8 bg-muted/30 rounded-2xl border border-border hover:border-accent/50 transition-colors"
            >
              <div className="flex items-center gap-2 mb-4 text-sm font-medium text-accent">
                <BookOpen size={16} />
                <span>{blog.intent}</span>
              </div>
              <h2 className="text-2xl font-bold mb-4 group-hover:text-accent transition-colors">{blog.title}</h2>
              <p className="text-muted-foreground leading-relaxed mb-8 flex-grow">
                {blog.summary}
              </p>
              <div className="flex items-center justify-between mt-auto pt-6 border-t border-border">
                <span className="text-sm text-muted-foreground">{blog.date}</span>
                <Link to="#" className="inline-flex items-center gap-2 text-sm font-medium text-foreground group-hover:text-accent transition-colors">
                  Read Article <ArrowRight size={16} className="group-hover:translate-x-1 transition-transform" />
                </Link>
              </div>
            </motion.article>
          ))}
        </div>
      </div>
    </PageWrapper>
  );
}
