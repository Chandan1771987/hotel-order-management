require 'test_helper'

class CustomerInfosControllerTest < ActionDispatch::IntegrationTest
  setup { sign_in create_user }

  test 'creates a customer' do
    assert_difference 'CustomerInfo.count', 1 do
      post customer_infos_path, params: { customer_info: { name: 'Asha', city: 'Bengaluru' } }
    end
    assert_equal 'Bengaluru', CustomerInfo.last.city
  end
end
