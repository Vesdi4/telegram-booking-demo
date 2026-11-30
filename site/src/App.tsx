import { Barbers, DemoBar, Faq, Footer, Header, Hero, HowTo, Prices, Reviews, StickyBook, Visit } from "@/components/site/sections";

export default function App() {
  return (
    <>
      <DemoBar />
      <Header />
      <main>
        <Hero />
        <Prices />
        <Barbers />
        <HowTo />
        <Reviews />
        <Visit />
        <Faq />
      </main>
      <Footer />
      <StickyBook />
    </>
  );
}
