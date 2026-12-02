
import HeroSection from '../src/components/HroiSection'
import SpecialOffers from '../src/components/SpecialOffers'
import NewArrivals from '../src/components/NewArrivals'
import ProductsSection from "../src/components/ProductsSection";



const home = () => {
  return (
    <>
        <HeroSection/>
      <SpecialOffers />
      <NewArrivals />
      <ProductsSection />
    </>
  )
}

export default home