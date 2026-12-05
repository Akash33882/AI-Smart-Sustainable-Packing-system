"""Steady-state expected burdens per fill for a returnable package pool."""
def compare_reuse(s):
    survival = s['return_rate_pct'] / 100 * (1 - s['replacement_pct'] / 100)
    fills = sum(survival ** i for i in range(s['cycle_limit']))
    new = s['monthly_fills'] / fills
    washes = s['monthly_fills'] - new
    returns = s['monthly_fills'] * s['return_rate_pct'] / 100
    single_mass = s['monthly_fills'] * s['single_weight_g'] / 1000
    reusable_mass = new * s['reusable_weight_g'] / 1000
    single_cost = s['monthly_fills'] * s['single_cost_inr']
    reusable_cost = new*s['reusable_cost_inr'] + washes*s['wash_cost_inr'] + returns*s['return_transport_inr']
    return {'expected_fills_per_reusable':fills,'new_reusable_packages_per_month':new,
            'single_use_material_kg':single_mass,'reusable_material_kg':reusable_mass,
            'monthly_material_saving_kg':single_mass-reusable_mass,
            'monthly_cleaning_water_l':washes*s['cleaning_water_l'],'monthly_returned_packs':returns,
            'single_use_cost_inr':single_cost,'reusable_cost_inr':reusable_cost,'monthly_saving_inr':single_cost-reusable_cost}
