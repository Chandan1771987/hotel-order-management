require 'test_helper'

class Admin::DashboardControllerTest < ActionDispatch::IntegrationTest
  setup { sign_in create_user(role: User::ADMIN) }

  test 'shows todays totals and open orders' do
    order = create_order(quantity: 2, payment_status: 'paid')
    get admin_root_path
    assert_select '.card', /Sales\s+₹120.00/
    assert_select '.card', /Collected\s+₹120.00/
    assert_select 'td a', order.id.to_s
  end

  test 'renders with no orders at all' do
    get admin_root_path
    assert_response :success
    assert_select 'p', 'No orders are waiting.'
  end
end
