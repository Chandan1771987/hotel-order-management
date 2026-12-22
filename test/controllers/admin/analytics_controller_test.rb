require 'test_helper'

class Admin::AnalyticsControllerTest < ActionDispatch::IntegrationTest
  setup { sign_in create_user(role: User::ADMIN) }

  test 'charts the sales in range' do
    create_order(quantity: 2, created_at: Time.zone.local(2026, 3, 10, 13))
    get admin_analytics_path(from: '2026-03-09', to: '2026-03-10')
    assert_select 'canvas[data-chart]', 3
    spec = JSON.parse(css_select('canvas[data-chart]').first['data-chart'])
    assert_equal [['9 Mar', '10 Mar'], [0.0, 120.0]], spec.values_at('labels', 'values')
    assert_select '.card', /Busiest hour\s+1 PM/
  end

  test 'says so when there is nothing to chart' do
    get admin_analytics_path
    assert_select '.message', 'No orders in these dates.'
    assert_select 'canvas', 0
  end
end
