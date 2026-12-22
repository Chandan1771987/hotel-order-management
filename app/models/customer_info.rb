class CustomerInfo < ApplicationRecord

  KEYS = [:name, :last_name, :house_no, :street, :area, :city, :state, :pincode, :landmark, :email, :phone_no]

  has_many :orders, foreign_key: :customer_id, dependent: :restrict_with_error
end
