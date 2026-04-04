import { Helmet } from 'react-helmet-async';
import { personalInfo } from '@/data/resume';

interface SEOProps {
  title?: string;
  description?: string;
  type?: string;
  schema?: any;
}

export function SEO({ title, description, type = 'website', schema }: SEOProps) {
  const siteTitle = title ? `${title} | ${personalInfo.name}` : personalInfo.name;
  const siteDesc = description || personalInfo.seoDescription;

  const defaultSchema = {
    "@context": "https://schema.org",
    "@type": "Person",
    "name": personalInfo.name,
    "jobTitle": personalInfo.title,
    "url": typeof window !== 'undefined' ? window.location.origin : '',
    "sameAs": [],
    "worksFor": {
      "@type": "Organization",
      "name": "Dreams Network & Technology"
    }
  };

  const finalSchema = schema || defaultSchema;

  return (
    <Helmet>
      <title>{siteTitle}</title>
      <meta name="description" content={siteDesc} />
      <meta property="og:title" content={siteTitle} />
      <meta property="og:description" content={siteDesc} />
      <meta property="og:type" content={type} />
      <meta name="twitter:card" content="summary_large_image" />
      <meta name="twitter:title" content={siteTitle} />
      <meta name="twitter:description" content={siteDesc} />
      <script type="application/ld+json">
        {JSON.stringify(finalSchema)}
      </script>
    </Helmet>
  );
}
