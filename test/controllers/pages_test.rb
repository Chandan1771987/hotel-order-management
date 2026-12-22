require 'test_helper'

class PagesTest < ActionDispatch::IntegrationTest
  setup do
    @order = create_order
    sign_in create_user
  end

  test 'every page renders' do
    paths = [
      orders_path, new_order_path, order_path(@order), edit_order_path(@order),
      menu_items_path, new_menu_item_path, menu_item_path(@order.menu_item), edit_menu_item_path(@order.menu_item),
      customer_infos_path, new_customer_info_path, customer_info_path(@order.customer_info),
      edit_customer_info_path(@order.customer_info),
      order_delivery_info_index_path, new_order_delivery_info_path, order_delivery_info_path(@order.delivery_info),
      edit_order_delivery_info_path(@order.delivery_info),
      order_payment_info_index_path, new_order_payment_info_path, order_payment_info_path(@order.payment_info),
      edit_order_payment_info_path(@order.payment_info)
    ]
    paths.each do |path|
      get path
      assert_response :success, path
    end
  end

  test 'pages require login' do
    sign_out :user
    get orders_path
    assert_redirected_to new_user_session_path
  end
end
