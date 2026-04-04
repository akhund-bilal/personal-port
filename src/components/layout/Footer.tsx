import { personalInfo } from '@/data/resume';
import { Mail, Phone, MapPin } from 'lucide-react';

export function Footer() {
  return (
    <footer className="border-t border-border py-12 mt-24">
      <div className="container mx-auto px-6 md:px-12 grid grid-cols-1 md:grid-cols-3 gap-8">
        <div>
          <h3 className="text-xl font-bold mb-4">{personalInfo.name}</h3>
          <p className="text-muted-foreground text-sm max-w-xs">
            {personalInfo.title}
          </p>
        </div>
        <div>
          <h4 className="font-semibold mb-4">Contact</h4>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li className="flex items-center gap-2">
              <Mail size={16} />
              <a href={`mailto:${personalInfo.email}`} className="hover:text-primary transition-colors">
                {personalInfo.email}
              </a>
            </li>
            <li className="flex items-center gap-2">
              <Phone size={16} />
              <a href={`tel:${personalInfo.phone}`} className="hover:text-primary transition-colors">
                {personalInfo.phone}
              </a>
            </li>
            <li className="flex items-center gap-2">
              <MapPin size={16} />
              <span>{personalInfo.location}</span>
            </li>
          </ul>
        </div>
        <div>
          <h4 className="font-semibold mb-4">Legal</h4>
          <p className="text-sm text-muted-foreground">
            &copy; {new Date().getFullYear()} {personalInfo.name}. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
}
