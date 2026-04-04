import { motion } from 'motion/react';
import { PageWrapper } from '@/components/layout/PageWrapper';
import { SEO } from '@/components/SEO';
import { projects, personalInfo } from '@/data/resume';
import { CheckCircle2 } from 'lucide-react';

export default function Projects() {
  const projectsSchema = {
    "@context": "https://schema.org",
    "@type": "ItemList",
    "itemListElement": projects.map((project, index) => ({
      "@type": "ListItem",
      "position": index + 1,
      "item": {
        "@type": "CreativeWork",
        "name": project.title,
        "description": project.description,
        "author": {
          "@type": "Person",
          "name": personalInfo.name
        }
      }
    }))
  };

  return (
    <PageWrapper>
      <SEO title="Case Studies" description="Detailed case studies of IT infrastructure projects and transformations." schema={projectsSchema} />
      <div className="container mx-auto px-6 md:px-12 max-w-5xl">
        <header className="mb-16">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tighter mb-4">Case Studies</h1>
          <p className="text-xl text-muted-foreground">Deep dives into key infrastructure transformations and their business impact.</p>
        </header>

        <div className="space-y-24">
          {projects.map((project, index) => (
            <motion.article
              key={project.id}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-100px" }}
              transition={{ duration: 0.5 }}
              className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start"
            >
              <div className="lg:col-span-4 lg:sticky lg:top-32">
                <h2 className="text-2xl font-bold mb-2">{project.title}</h2>
                <p className="text-accent font-medium mb-6">{project.client}</p>
                <div className="flex flex-wrap gap-2">
                  {project.tags.map(tag => (
                    <span key={tag} className="px-3 py-1 text-xs font-medium bg-muted border border-border rounded-full text-muted-foreground">
                      {tag}
                    </span>
                  ))}
                </div>
              </div>
              
              <div className="lg:col-span-8 bg-muted/30 p-8 md:p-10 rounded-2xl border border-border">
                <h3 className="text-xl font-semibold mb-4">Overview</h3>
                <p className="text-muted-foreground leading-relaxed mb-8">
                  {project.description}
                </p>
                
                <h3 className="text-xl font-semibold mb-4">Key Outcomes</h3>
                <ul className="space-y-4">
                  {project.outcomes.map((outcome, i) => (
                    <li key={i} className="flex items-start gap-3">
                      <CheckCircle2 className="w-5 h-5 text-accent flex-shrink-0 mt-0.5" />
                      <span className="text-muted-foreground leading-relaxed">{outcome}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </motion.article>
          ))}
        </div>
      </div>
    </PageWrapper>
  );
}
