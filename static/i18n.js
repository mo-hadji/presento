/* Interface strings for the app shell. One table per language; the deck text
   is generated separately by the Python engine.
   Keys are stable; {placeholders} are filled by t(). */

const I18N = {
  en: {
    dir: 'ltr',
    'app.tagline': 'Type a topic, get a full deck',
    'shell.label': 'Interface language',
    'decklang.label': 'Deck language',
    'theme.label': 'Theme',
    'length.label': 'Length',
    'lang.auto': 'Auto',
    'length.short': 'Short · 7 slides',
    'length.standard': 'Standard · 10 slides',
    'length.long': 'Detailed · 12 slides',
    'topic.label': 'Topic',
    'topic.placeholder': 'e.g. Renewable energy in Morocco',
    'generate': 'Generate',
    'empty.heading': 'What is the presentation about?',
    'empty.body': 'One topic is enough. Presento builds the title, agenda, content slides and closing, then hands you a file.',
    'stage.preview': 'Preview',
    'stage.none': 'Nothing generated yet',
    'stage.empty': 'Your slides appear here, one card per slide.',
    'stage.meta': '{n} slides · {lang} · {dir} · click a slide to enlarge',
    'dir.rtl': 'right-to-left',
    'dir.ltr': 'left-to-right',
    'card.slides': '{n} slides',
    'btn.pptx': 'Download PPTX',
    'btn.pdf': 'Download PDF',
    'status.building': 'Building…',
    'status.writingPptx': 'Writing the PPTX…',
    'status.renderingPdf': 'Rendering the PDF, a few seconds…',
    'status.saved': 'Saved {name} ({kb} KB)',
    'status.failed': 'Failed: {msg}',
    'error.generate': 'Could not build that deck: {msg}',
  },

  fr: {
    dir: 'ltr',
    'app.tagline': 'Un sujet, une présentation complète',
    'shell.label': "Langue de l'interface",
    'decklang.label': 'Langue de la présentation',
    'theme.label': 'Thème',
    'length.label': 'Longueur',
    'lang.auto': 'Auto',
    'length.short': 'Court · 7 diapositives',
    'length.standard': 'Standard · 10 diapositives',
    'length.long': 'Détaillé · 12 diapositives',
    'topic.label': 'Sujet',
    'topic.placeholder': 'ex. La transformation numérique des PME',
    'generate': 'Générer',
    'empty.heading': 'De quoi parle la présentation ?',
    'empty.body': "Un sujet suffit. Presento construit le titre, l'ordre du jour, les diapositives et la conclusion, puis vous remet le fichier.",
    'stage.preview': 'Aperçu',
    'stage.none': "Rien de généré pour l'instant",
    'stage.empty': 'Vos diapositives apparaissent ici, une carte par diapositive.',
    'stage.meta': "{n} diapositives · {lang} · {dir} · cliquez sur une diapositive pour l'agrandir",
    'dir.rtl': 'droite à gauche',
    'dir.ltr': 'gauche à droite',
    'card.slides': '{n} diapositives',
    'btn.pptx': 'Télécharger PPTX',
    'btn.pdf': 'Télécharger PDF',
    'status.building': 'Création…',
    'status.writingPptx': 'Écriture du PPTX…',
    'status.renderingPdf': 'Rendu du PDF, quelques secondes…',
    'status.saved': 'Enregistré : {name} ({kb} Ko)',
    'status.failed': 'Échec : {msg}',
    'error.generate': 'Impossible de créer cette présentation : {msg}',
  },

  ar: {
    dir: 'rtl',
    'app.tagline': 'اكتب موضوعاً واحصل على عرض كامل',
    'shell.label': 'لغة الواجهة',
    'decklang.label': 'لغة العرض',
    'theme.label': 'المظهر',
    'length.label': 'الطول',
    'lang.auto': 'تلقائي',
    'length.short': 'قصير · 7 شرائح',
    'length.standard': 'عادي · 10 شرائح',
    'length.long': 'مفصّل · 12 شريحة',
    'topic.label': 'الموضوع',
    'topic.placeholder': 'مثال: الطاقة المتجددة في المغرب',
    'generate': 'أنشئ العرض',
    'empty.heading': 'عن ماذا سيكون العرض؟',
    'empty.body': 'موضوع واحد يكفي. يُنشئ Presento العنوان وجدول الأعمال وشرائح المحتوى والخاتمة، ثم يسلّمك الملف.',
    'stage.preview': 'معاينة',
    'stage.none': 'لم يُنشأ أي عرض بعد',
    'stage.empty': 'تظهر شرائحك هنا، بطاقة لكل شريحة.',
    'stage.meta': '{n} شرائح · {lang} · {dir} · اضغط على شريحة لتكبيرها',
    'dir.rtl': 'من اليمين إلى اليسار',
    'dir.ltr': 'من اليسار إلى اليمين',
    'card.slides': '{n} شرائح',
    'btn.pptx': 'تحميل PPTX',
    'btn.pdf': 'تحميل PDF',
    'status.building': 'جارٍ الإنشاء…',
    'status.writingPptx': 'جارٍ كتابة ملف PPTX…',
    'status.renderingPdf': 'جارٍ إعداد ملف PDF، بضع ثوانٍ…',
    'status.saved': 'تم الحفظ: {name} ({kb} كيلوبايت)',
    'status.failed': 'فشل: {msg}',
    'error.generate': 'تعذّر إنشاء هذا العرض: {msg}',
  },
};

const SHELL_LANGS = ['en', 'fr', 'ar'];

function translate(lang, key, vars) {
  const table = I18N[lang] || I18N.en;
  let text = table[key];
  if (text === undefined) text = I18N.en[key] !== undefined ? I18N.en[key] : key;
  if (vars) {
    Object.keys(vars).forEach((k) => {
      text = text.replace(new RegExp('\\{' + k + '\\}', 'g'), vars[k]);
    });
  }
  return text;
}
