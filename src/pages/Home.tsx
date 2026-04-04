import { Link } from 'react-router-dom';
import { motion } from 'motion/react';
import { ArrowRight, Terminal, Server, Shield } from 'lucide-react';
import { PageWrapper } from '@/components/layout/PageWrapper';
import { SEO } from '@/components/SEO';
import { personalInfo, projects } from '@/data/resume';

export default function Home() {
  const faqSchema = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    "mainEntity": [
      {
        "@type": "Question",
        "name": "What is your primary area of expertise?",
        "acceptedAnswer": {
          "@type": "Answer",
          "text": "My core expertise lies in IT infrastructure modernization, Disaster Recovery (DR), Business Continuity Planning (BCP), and enterprise cloud integration (VMware, Office 365, MS Exchange)."
        }
      },
      {
        "@type": "Question",
        "name": "Do you have experience with industrial IT operations?",
        "acceptedAnswer": {
          "@type": "Answer",
          "text": "Yes, I have extensive experience managing plant-level IT operations, including my tenure at DG Khan Cement where I directed IT operations for 470+ users across production plants."
        }
      },
      {
        "@type": "Question",
        "name": "Are you available for consulting or full-time roles?",
        "acceptedAnswer": {
          "@type": "Answer",
          "text": "I am currently available for strategic IT leadership roles, consulting engagements, and infrastructure modernization projects. Please reach out via the Contact page."
        }
      }
    ]
  };

  return (
    <PageWrapper>
      <SEO title="Home" schema={faqSchema} />
      <div className="container mx-auto px-6 md:px-12">
        {/* Hero Section */}
        <section className="py-20 md:py-32">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="max-w-4xl"
          >
            <h1 className="text-5xl md:text-7xl font-bold tracking-tighter mb-6 leading-tight">
              Strategic IT Leader & <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-accent to-blue-400">
                Infrastructure Expert
              </span>
            </h1>
            <p className="text-xl md:text-2xl text-muted-foreground mb-10 max-w-2xl leading-relaxed">
              Driving IT infrastructure modernization, ERP optimization, and digital transformation for enterprise scale.
            </p>
            <div className="flex flex-wrap gap-4">
              <Link
                to="/projects"
                className="inline-flex items-center justify-center px-6 py-3 text-sm font-medium text-primary-foreground bg-primary rounded-md hover:bg-primary/90 transition-colors"
              >
                View Case Studies
              </Link>
              <Link
                to="/contact"
                className="inline-flex items-center justify-center px-6 py-3 text-sm font-medium text-primary bg-transparent border border-border rounded-md hover:bg-muted transition-colors"
              >
                Contact Me
              </Link>
            </div>
          </motion.div>
        </section>

        {/* Summary Section */}
        <section className="py-20 border-t border-border">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-12 items-start">
            <div>
              <h2 className="text-3xl font-bold mb-6">Executive Summary</h2>
              <p className="text-muted-foreground leading-relaxed text-lg">
                {personalInfo.summary}
              </p>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              <div className="p-6 bg-muted rounded-xl border border-border">
                <Server className="w-8 h-8 text-accent mb-4" />
                <h3 className="font-semibold mb-2">Infrastructure</h3>
                <p className="text-sm text-muted-foreground">VMware, Hyper-V, Windows Server, Datacenter Design</p>
              </div>
              <div className="p-6 bg-muted rounded-xl border border-border">
                <Shield className="w-8 h-8 text-accent mb-4" />
                <h3 className="font-semibold mb-2">Resilience</h3>
                <p className="text-sm text-muted-foreground">Disaster Recovery, BCP, Veeam Backup, High Availability</p>
              </div>
              <div className="p-6 bg-muted rounded-xl border border-border sm:col-span-2">
                <Terminal className="w-8 h-8 text-accent mb-4" />
                <h3 className="font-semibold mb-2">Cloud & Communications</h3>
                <p className="text-sm text-muted-foreground">Office 365, MS Exchange Hybrid, Cisco Networking, Fortinet</p>
              </div>
            </div>
          </div>
        </section>

        {/* Featured Projects */}
        <section className="py-20 border-t border-border">
          <div className="flex justify-between items-end mb-12">
            <div>
              <h2 className="text-3xl font-bold mb-4">Featured Case Studies</h2>
              <p className="text-muted-foreground">High-impact infrastructure transformations.</p>
            </div>
            <Link to="/projects" className="hidden md:flex items-center gap-2 text-sm font-medium text-accent hover:underline">
              View all <ArrowRight size={16} />
            </Link>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {projects.slice(0, 4).map((project, index) => (
              <motion.div
                key={project.id}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="group p-8 bg-muted/50 rounded-2xl border border-border hover:border-accent/50 transition-colors"
              >
                <div className="mb-4 flex flex-wrap gap-2">
                  {project.tags.slice(0, 2).map(tag => (
                    <span key={tag} className="px-3 py-1 text-xs font-medium bg-background border border-border rounded-full text-muted-foreground">
                      {tag}
                    </span>
                  ))}
                </div>
                <h3 className="text-xl font-bold mb-2 group-hover:text-accent transition-colors">{project.title}</h3>
                <p className="text-sm text-muted-foreground mb-4">{project.client}</p>
                <p className="text-muted-foreground mb-6 line-clamp-2">{project.description}</p>
                <Link to="/projects" className="inline-flex items-center gap-2 text-sm font-medium">
                  Read Case Study <ArrowRight size={16} className="group-hover:translate-x-1 transition-transform" />
                </Link>
              </motion.div>
            ))}
          </div>
          <div className="mt-8 md:hidden">
            <Link to="/projects" className="inline-flex items-center gap-2 text-sm font-medium text-accent hover:underline">
              View all projects <ArrowRight size={16} />
            </Link>
          </div>
        </section>

        {/* FAQ Section */}
        <section className="py-20 border-t border-border">
          <div className="max-w-3xl mx-auto text-center">
            <h2 className="text-3xl font-bold mb-8">Frequently Asked Questions</h2>
            <div className="space-y-6 text-left mb-10">
              <div className="p-6 bg-muted/30 rounded-xl border border-border">
                <h3 className="text-lg font-semibold mb-2">What is your primary area of expertise?</h3>
                <p className="text-muted-foreground">My core expertise lies in IT infrastructure modernization, Disaster Recovery (DR), Business Continuity Planning (BCP), and enterprise cloud integration (VMware, Office 365, MS Exchange).</p>
              </div>
              <div className="p-6 bg-muted/30 rounded-xl border border-border">
                <h3 className="text-lg font-semibold mb-2">Do you have experience with industrial IT operations?</h3>
                <p className="text-muted-foreground">Yes, I have extensive experience managing plant-level IT operations, including my tenure at DG Khan Cement where I directed IT operations for 470+ users across production plants.</p>
              </div>
              <div className="p-6 bg-muted/30 rounded-xl border border-border">
                <h3 className="text-lg font-semibold mb-2">Are you available for consulting or full-time roles?</h3>
                <p className="text-muted-foreground">I am currently available for strategic IT leadership roles, consulting engagements, and infrastructure modernization projects. Please reach out via the Contact page.</p>
              </div>
            </div>
            <Link
              to="/faq"
              className="inline-flex items-center justify-center px-6 py-3 text-sm font-medium text-primary bg-transparent border border-border rounded-md hover:bg-muted transition-colors"
            >
              View All FAQs <ArrowRight size={16} className="ml-2" />
            </Link>
          </div>
        </section>
      </div>
    </PageWrapper>
  );
}
