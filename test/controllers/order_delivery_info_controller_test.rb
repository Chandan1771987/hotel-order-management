require 'test_helper'

class OrderDeliveryInfoControllerTest < ActionDispatch::IntegrationTest
  setup do
    sign_in create_user
    @delivery = create_order.delivery_info
  end

  test 'updates the delivery status' do
    patch order_delivery_info_path(@delivery), params: { order_delivery_info: { status: OrderDeliveryInfo::DELIVERED } }
    assert_redirected_to order_delivery_info_path(@delivery)
    assert_equal OrderDeliveryInfo::DELIVERED, @delivery.reload.status
  end

  test 'orders still list after a delivery record is destroyed' do
    delete order_delivery_info_path(@delivery)
    assert_redirected_to order_delivery_info_index_path
    get orders_path
    assert_response :success
  end
end
