import { motion } from 'motion/react';
import { PageWrapper } from '@/components/layout/PageWrapper';
import { SEO } from '@/components/SEO';
import { experience } from '@/data/resume';

export default function Experience() {
  return (
    <PageWrapper>
      <SEO title="Experience" description="Professional experience and career history of Engr. Akhwand Ahmed Bilal." />
      <div className="container mx-auto px-6 md:px-12 max-w-4xl">
        <header className="mb-16">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tighter mb-4">Professional Experience</h1>
          <p className="text-xl text-muted-foreground">A track record of leadership in IT infrastructure and operations.</p>
        </header>

        <div className="space-y-16">
          {experience.map((job, index) => (
            <motion.div
              key={job.id}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-100px" }}
              transition={{ duration: 0.5 }}
              className="relative pl-8 md:pl-0"
            >
              <div className="md:grid md:grid-cols-4 md:gap-8 items-start">
                <div className="mb-4 md:mb-0 md:col-span-1 md:text-right md:pr-8 md:border-r md:border-border md:sticky md:top-32">
                  <p className="text-sm font-medium text-muted-foreground">{job.startDate} – {job.endDate}</p>
                  <p className="text-sm text-muted-foreground mt-1">{job.location}</p>
                </div>
                <div className="md:col-span-3 relative">
                  {/* Timeline dot for mobile */}
                  <div className="absolute -left-[39px] top-1.5 w-3 h-3 bg-accent rounded-full md:hidden"></div>
                  
                  <h2 className="text-2xl font-bold mb-1">{job.role}</h2>
                  <h3 className="text-lg text-accent mb-6">{job.company}</h3>
                  
                  <ul className="space-y-3">
                    {job.highlights.map((highlight, i) => (
                      <li key={i} className="flex items-start gap-3 text-muted-foreground">
                        <span className="mt-2 w-1.5 h-1.5 bg-border rounded-full flex-shrink-0"></span>
                        <span className="leading-relaxed">{highlight}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </PageWrapper>
  );
}
