import { PageWrapper } from '@/components/layout/PageWrapper';
import { SEO } from '@/components/SEO';
import { education, certifications, competencies } from '@/data/resume';
import { Award, GraduationCap, CheckCircle } from 'lucide-react';

export default function About() {
  return (
    <PageWrapper>
      <SEO title="About" description="About Engr. Akhwand Ahmed Bilal - Education, Certifications, and Core Competencies." />
      <div className="container mx-auto px-6 md:px-12 max-w-4xl">
        <header className="mb-16">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tighter mb-4">About Me</h1>
          <p className="text-xl text-muted-foreground">Background, education, and technical expertise.</p>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-12">
          <div className="md:col-span-2 space-y-12">
            <section>
              <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
                <GraduationCap className="text-accent" /> Education
              </h2>
              <div className="space-y-6">
                {education.map((edu, index) => (
                  <div key={index} className="p-6 bg-muted/50 rounded-xl border border-border">
                    <h3 className="font-bold text-lg">{edu.degree}</h3>
                    <p className="text-accent">{edu.institution}</p>
                    <p className="text-sm text-muted-foreground mt-2">{edu.period}</p>
                  </div>
                ))}
              </div>
            </section>

            <section>
              <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
                <Award className="text-accent" /> Certifications
              </h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {certifications.map((cert, index) => (
                  <div key={index} className="p-4 bg-muted/50 rounded-xl border border-border flex flex-col justify-between">
                    <span className="font-medium mb-2">{cert.name}</span>
                    <span className={`text-xs font-semibold px-2 py-1 rounded-full w-fit ${cert.status === 'Completed' ? 'bg-green-500/10 text-green-500' : 'bg-yellow-500/10 text-yellow-500'}`}>
                      {cert.status}
                    </span>
                  </div>
                ))}
              </div>
            </section>
          </div>

          <div className="md:col-span-1">
            <div className="sticky top-32 p-6 bg-muted/30 rounded-2xl border border-border">
              <h2 className="text-xl font-bold mb-6">Core Competencies</h2>
              <ul className="space-y-4">
                {competencies.map((comp, index) => (
                  <li key={index} className="flex items-start gap-3">
                    <CheckCircle className="w-5 h-5 text-accent flex-shrink-0" />
                    <span className="text-sm text-muted-foreground">{comp}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>
    </PageWrapper>
  );
}
