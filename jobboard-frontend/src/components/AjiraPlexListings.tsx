export default function AjiraPlexListings() {
  return <section className="publisher-collection" aria-labelledby="ajiraplex-heading">
    <h2 id="ajiraplex-heading" className="section-heading">Jobs from AjiraPlex</h2>
    <iframe className="ajiraplex-widget" title="Kenyan vacancies hosted by AjiraPlex"
      src="https://www.ajiraplex.com/partners/jobs/widget?country=KE&limit=5&page=1&title=Jobs%20in%20Kenya&theme=teal&partner=ijoboard"
      width="100%" height="520" loading="lazy" referrerPolicy="strict-origin-when-cross-origin" />
    <p className="collection-credit"><a href="https://www.ajiraplex.com/jobs/kenya" target="_blank" rel="noopener noreferrer">
      Browse all Kenya jobs on AjiraPlex</a></p>
  </section>;
}
