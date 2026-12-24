#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>

namespace {
struct Inputs {
    double area_ha=20.0, yield_potential_t_ha=6.5, seasonal_et0_mm=620.0;
    double crop_coefficient=1.05, seasonal_rainfall_mm=500.0, rainfall_effectiveness=0.80;
    double applied_irrigation_mm=180.0, irrigation_efficiency=0.85;
    double initial_soil_water_mm=80.0, soil_water_capacity_mm=140.0;
    double soil_available_n_kg_ha=45.0, fertilizer_n_kg_ha=110.0;
    double fertilizer_n_recovery=0.50, crop_n_requirement_kg_ha=140.0;
};
void print_help() {
    std::cout << "ASMIN native seasonal field scenario model (C++17)\n"
              << "Usage: asmin-native [--area-ha N] [--rainfall-mm N] [--irrigation-mm N]\n"
              << "                   [--soil-n N] [--fertilizer-n N] [--help]\n";
}
double parse_number(const std::string& text, const std::string& option) {
    std::size_t consumed=0; double value=0.0;
    try { value=std::stod(text,&consumed); }
    catch (const std::exception&) { throw std::invalid_argument("invalid numeric value for "+option); }
    if (consumed!=text.size() || !std::isfinite(value))
        throw std::invalid_argument("invalid finite numeric value for "+option);
    return value;
}
void validate(const Inputs& x) {
    const std::map<std::string,double> values={
        {"area_ha",x.area_ha},{"yield_potential_t_ha",x.yield_potential_t_ha},
        {"seasonal_et0_mm",x.seasonal_et0_mm},{"crop_coefficient",x.crop_coefficient},
        {"seasonal_rainfall_mm",x.seasonal_rainfall_mm},{"rainfall_effectiveness",x.rainfall_effectiveness},
        {"applied_irrigation_mm",x.applied_irrigation_mm},{"irrigation_efficiency",x.irrigation_efficiency},
        {"initial_soil_water_mm",x.initial_soil_water_mm},{"soil_water_capacity_mm",x.soil_water_capacity_mm},
        {"soil_available_n_kg_ha",x.soil_available_n_kg_ha},{"fertilizer_n_kg_ha",x.fertilizer_n_kg_ha},
        {"fertilizer_n_recovery",x.fertilizer_n_recovery},{"crop_n_requirement_kg_ha",x.crop_n_requirement_kg_ha}};
    for(const auto& item:values)
        if(!std::isfinite(item.second)||item.second<0.0)
            throw std::invalid_argument(item.first+" must be finite and non-negative");
    if(x.area_ha<=0.0||x.yield_potential_t_ha<=0.0||x.seasonal_et0_mm<=0.0||
       x.crop_coefficient<=0.0||x.soil_water_capacity_mm<=0.0||x.crop_n_requirement_kg_ha<=0.0)
        throw std::invalid_argument("area, yield, ET0, Kc, soil capacity, and crop N requirement must be positive");
    if(x.rainfall_effectiveness>1.0||x.irrigation_efficiency>1.0||x.fertilizer_n_recovery>1.0)
        throw std::invalid_argument("efficiency and recovery fractions must be between 0 and 1");
    if(x.initial_soil_water_mm>x.soil_water_capacity_mm)
        throw std::invalid_argument("initial soil water cannot exceed soil water capacity");
}
Inputs parse_arguments(int argc,char** argv) {
    Inputs x;
    std::map<std::string,double*> options={{"--area-ha",&x.area_ha},{"--rainfall-mm",&x.seasonal_rainfall_mm},
        {"--irrigation-mm",&x.applied_irrigation_mm},{"--soil-n",&x.soil_available_n_kg_ha},
        {"--fertilizer-n",&x.fertilizer_n_kg_ha}};
    for(int i=1;i<argc;++i) {
        const std::string option(argv[i]);
        if(option=="--help"||option=="-h"){print_help();std::exit(0);}
        const auto found=options.find(option);
        if(found==options.end()) throw std::invalid_argument("unknown option: "+option);
        if(i+1>=argc) throw std::invalid_argument("missing value for "+option);
        *found->second=parse_number(argv[++i],option);
    }
    return x;
}
void run(const Inputs& x) {
    const double demand=x.seasonal_et0_mm*x.crop_coefficient;
    const double effective_rain=x.seasonal_rainfall_mm*x.rainfall_effectiveness;
    const double effective_irrigation=x.applied_irrigation_mm*x.irrigation_efficiency;
    const double supply=effective_rain+effective_irrigation+x.initial_soil_water_mm;
    const double actual=std::min(demand,supply);
    const double water_ratio=std::min(1.0,actual/demand);
    const double available_n=x.soil_available_n_kg_ha+x.fertilizer_n_kg_ha*x.fertilizer_n_recovery;
    const double nitrogen_ratio=std::min(1.0,available_n/x.crop_n_requirement_kg_ha);
    const double yield_index=std::pow(water_ratio,0.75)*std::pow(nitrogen_ratio,0.25);
    const double yield=x.yield_potential_t_ha*yield_index;
    const double production=yield*x.area_ha;
    const double water_m3=actual*x.area_ha*10.0;
    const double productivity=water_m3>0.0?production*1000.0/water_m3:0.0;
    std::cout<<std::fixed<<std::setprecision(2)
       <<"ASMIN native seasonal field scenario\n"
       <<"Crop water demand: "<<demand<<" mm\n"
       <<"Effective water supply: "<<supply<<" mm\n"
       <<"Water sufficiency: "<<water_ratio*100.0<<"%\n"
       <<"Nitrogen sufficiency: "<<nitrogen_ratio*100.0<<"%\n"
       <<"Water deficit: "<<std::max(0.0,demand-actual)<<" mm\n"
       <<"Estimated yield: "<<yield<<" t/ha\n"
       <<"Estimated production: "<<production<<" t\n"
       <<"Water productivity: "<<productivity<<" kg/m3\n"
       <<"Note: indicative heuristic, not a calibrated field forecast.\n";
}
}
int main(int argc,char** argv) {
    try { const Inputs input=parse_arguments(argc,argv); validate(input); run(input); return 0; }
    catch(const std::exception& error){std::cerr<<"Error: "<<error.what()<<'\n';return 2;}
}
