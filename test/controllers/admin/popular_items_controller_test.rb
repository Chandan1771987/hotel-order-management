require 'test_helper'

class Admin::PopularItemsControllerTest < ActionDispatch::IntegrationTest
  setup { sign_in create_user(role: User::ADMIN) }

  test 'lists sold items' do
    create_order(quantity: 6)
    get admin_popular_items_path
    assert_select 'tbody tr', /1\s+Masala Dosa\s+Uncategorised\s+6\s+New sales\s+1\s+₹360.00\s+100%/
  end

  test 'renders with no orders' do
    get admin_popular_items_path
    assert_select '.message', 'No orders in these dates.'
  end
end
