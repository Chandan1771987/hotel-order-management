require 'test_helper'

class Admin::EarningsControllerTest < ActionDispatch::IntegrationTest
  setup do
    sign_in create_user(role: User::ADMIN)
    create_order(quantity: 2, payment_status: 'paid', created_at: Time.zone.local(2026, 3, 10, 9))
    create_order(quantity: 1, created_at: Time.zone.local(2026, 3, 12, 9))
  end

  test 'lists every day in the range, including quiet ones' do
    get admin_earnings_path(from: '2026-03-10', to: '2026-03-12')
    assert_select 'tbody tr', 3
    assert_select 'tbody tr:last-child', /10 Mar 2026\s+1\s+2\s+₹120.00\s+₹120.00\s+₹0.00/
  end

  test 'exports csv' do
    get admin_earnings_path(format: :csv, from: '2026-03-10', to: '2026-03-12')
    rows = CSV.parse(response.body)
    assert_equal ['2026-03-10', '1', '2', '120.0', '120.0', '0.0'], rows[1]
    assert_equal ['2026-03-11', '0', '0', '0.0', '0.0', '0.0'], rows[2]
    assert_equal ['2026-03-12', '1', '1', '60.0', '0.0', '60.0'], rows[3]
  end

  test 'copes with bad, reversed and very long ranges' do
    { { from: 'nope', to: '' } => 30, { from: '2026-03-12', to: '2026-03-10' } => 3, { from: '1900-01-01', to: '2026-03-10' } => 366 }.each do |range, days|
      get admin_earnings_path(range)
      assert_select 'tbody tr', days
    end
  end

  test 'staff cannot export' do
    sign_in create_user
    get admin_earnings_path(format: :csv)
    assert_redirected_to root_path
  end
end
